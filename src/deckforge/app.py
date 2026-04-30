"""FastAPI app — server-rendered with Jinja2 + htmx.

Why server-rendered: a solo founder cannot afford to maintain a JS frontend
toolchain. Jinja + htmx gives us interactive UX (form submits without page
refreshes, partial updates) with zero build step.

Routes:
  GET  /                  landing page
  GET  /signup, POST      signup
  GET  /login, POST       login
  POST /logout
  GET  /app               dashboard (auth required)
  GET  /app/new           new deck form
  POST /app/new           generate deck
  GET  /app/d/{id}        deck detail
  GET  /app/d/{id}/download download .pptx
  GET  /pricing           pricing page
  POST /billing/checkout  create Stripe checkout session
  POST /billing/webhook   Stripe webhook handler
"""

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

import stripe
import structlog
from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile, status
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlmodel.ext.asyncio.session import AsyncSession

from .ai import DeterministicGenerator, make_generator
from .auth import SessionCodec, hash_password, verify_password
from .database import init_db, make_engine, make_session_factory
from .db import BrandPreset, Deck as DeckRow, User
from .service import DeckService, QuotaExceeded
from .settings import Settings, get_settings
from .theme import BrandInputs


log = structlog.get_logger()


# ---------------------------------------------------------------------------
# Lifespan — set up engine, session factory, generator
# ---------------------------------------------------------------------------


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings: Settings = app.state.settings
    engine = make_engine(settings)
    app.state.engine = engine
    app.state.session_factory = make_session_factory(engine)
    app.state.generator = make_generator(settings.anthropic_api_key)
    app.state.session_codec = SessionCodec(settings.secret_key)
    settings.storage_dir.mkdir(parents=True, exist_ok=True)
    Path("./data").mkdir(parents=True, exist_ok=True)
    await init_db(engine)
    if settings.stripe_secret_key:
        stripe.api_key = settings.stripe_secret_key
    log.info("app_started", debug=settings.debug)
    yield
    await engine.dispose()


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    app = FastAPI(title=settings.app_name, lifespan=lifespan)
    app.state.settings = settings

    templates = Jinja2Templates(directory=str(Path(__file__).parent / "web" / "templates"))
    app.state.templates = templates

    static_dir = Path(__file__).parent / "web" / "static"
    static_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

    register_routes(app)
    return app


# ---------------------------------------------------------------------------
# Dependencies
# ---------------------------------------------------------------------------


async def get_session(request: Request):
    factory = request.app.state.session_factory
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def get_current_user(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> User | None:
    token = request.cookies.get("session")
    if not token:
        return None
    codec: SessionCodec = request.app.state.session_codec
    user_id = codec.decode(token)
    if user_id is None:
        return None
    return await session.get(User, user_id)


async def require_user(
    user: Annotated[User | None, Depends(get_current_user)],
) -> User:
    if user is None:
        raise HTTPException(status_code=303, headers={"Location": "/login"})
    return user


def get_deck_service(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> DeckService:
    settings: Settings = request.app.state.settings
    return DeckService(
        session=session,
        generator=request.app.state.generator,
        storage_dir=settings.storage_dir,
        free_limit=settings.free_decks_per_month,
        pro_limit=settings.pro_decks_per_month,
    )


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


def register_routes(app: FastAPI) -> None:
    templates: Jinja2Templates = app.state.templates

    # ----- public -----

    @app.get("/", response_class=HTMLResponse)
    async def landing(request: Request, user: Annotated[User | None, Depends(get_current_user)]):
        return templates.TemplateResponse(
            request, "landing.html", {"user": user}
        )

    @app.get("/pricing", response_class=HTMLResponse)
    async def pricing(request: Request, user: Annotated[User | None, Depends(get_current_user)]):
        return templates.TemplateResponse(request, "pricing.html", {"user": user})

    # ----- auth -----

    @app.get("/signup", response_class=HTMLResponse)
    async def signup_form(request: Request):
        return templates.TemplateResponse(request, "signup.html", {})

    @app.post("/signup")
    async def signup(
        request: Request,
        email: Annotated[str, Form()],
        password: Annotated[str, Form(min_length=8)],
        session: Annotated[AsyncSession, Depends(get_session)],
    ):
        email = email.strip().lower()
        existing = await session.execute(select(User).where(User.email == email))
        if existing.scalar_one_or_none() is not None:
            return templates.TemplateResponse(
                request, "signup.html",
                {"error": "An account with that email already exists."},
                status_code=400,
            )
        user = User(email=email, password_hash=hash_password(password))
        session.add(user)
        await session.commit()
        await session.refresh(user)

        codec: SessionCodec = request.app.state.session_codec
        response = RedirectResponse("/app", status_code=303)
        response.set_cookie(
            "session", codec.encode(user.id),  # type: ignore[arg-type]
            httponly=True, secure=not request.app.state.settings.debug, samesite="lax",
            max_age=60 * 60 * 24 * 30,
        )
        return response

    @app.get("/login", response_class=HTMLResponse)
    async def login_form(request: Request):
        return templates.TemplateResponse(request, "login.html", {})

    @app.post("/login")
    async def login(
        request: Request,
        email: Annotated[str, Form()],
        password: Annotated[str, Form()],
        session: Annotated[AsyncSession, Depends(get_session)],
    ):
        email = email.strip().lower()
        result = await session.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()
        if user is None or not verify_password(password, user.password_hash):
            return templates.TemplateResponse(
                request, "login.html",
                {"error": "Invalid email or password."},
                status_code=400,
            )

        codec: SessionCodec = request.app.state.session_codec
        response = RedirectResponse("/app", status_code=303)
        response.set_cookie(
            "session", codec.encode(user.id),  # type: ignore[arg-type]
            httponly=True, secure=not request.app.state.settings.debug, samesite="lax",
            max_age=60 * 60 * 24 * 30,
        )
        return response

    @app.post("/logout")
    async def logout():
        response = RedirectResponse("/", status_code=303)
        response.delete_cookie("session")
        return response

    # ----- app -----

    @app.get("/app", response_class=HTMLResponse)
    async def dashboard(
        request: Request,
        user: Annotated[User, Depends(require_user)],
        session: Annotated[AsyncSession, Depends(get_session)],
    ):
        result = await session.execute(
            select(DeckRow).where(DeckRow.user_id == user.id).order_by(DeckRow.created_at.desc())
        )
        decks = result.scalars().all()
        return templates.TemplateResponse(
            request, "dashboard.html", {"user": user, "decks": decks}
        )

    @app.get("/app/new", response_class=HTMLResponse)
    async def new_deck_form(
        request: Request,
        user: Annotated[User, Depends(require_user)],
        session: Annotated[AsyncSession, Depends(get_session)],
    ):
        # Load user's brand presets, default first
        result = await session.execute(
            select(BrandPreset)
            .where(BrandPreset.user_id == user.id)
            .order_by(BrandPreset.is_default.desc(), BrandPreset.created_at.desc())
        )
        presets = result.scalars().all()
        return templates.TemplateResponse(
            request, "new_deck.html", {"user": user, "presets": presets}
        )

    @app.post("/app/new")
    async def create_deck(
        request: Request,
        user: Annotated[User, Depends(require_user)],
        session: Annotated[AsyncSession, Depends(get_session)],
        service: Annotated[DeckService, Depends(get_deck_service)],
        brief: Annotated[str, Form()],
        title: Annotated[str, Form()] = "",
        headline: Annotated[str, Form()] = "",
        presenter: Annotated[str, Form()] = "",
        palette: Annotated[str, Form()] = "indigo",
        primary_custom: Annotated[str, Form()] = "",
        secondary_custom: Annotated[str, Form()] = "",
        background_custom: Annotated[str, Form()] = "",
        head_family: Annotated[str, Form()] = "Inter",
        body_family: Annotated[str, Form()] = "Inter",
        personality: Annotated[str, Form()] = "energetic_startup",
        logo: Annotated[UploadFile | None, File()] = None,
    ):
        settings: Settings = request.app.state.settings
        PALETTES = {
            "indigo": ("6366F1", "EC4899", "FAFAFA"),
            "purple": ("7C3AED", "06B6D4", "FAFAFA"),
            "orange": ("F97316", "FACC15", "FAFAFA"),
            "teal": ("14B8A6", "3B82F6", "FAFAFA"),
            "rose": ("E11D48", "F59E0B", "FAFAFA"),
            "black": ("000000", "6366F1", "FAFAFA"),
            "forest": ("059669", "10B981", "FAFAFA"),
            "slate": ("475569", "0EA5E9", "FAFAFA"),
        }
        p_pri, p_sec, p_bg = PALETTES.get(palette, PALETTES["indigo"])
        primary = primary_custom.strip() or p_pri
        secondary = secondary_custom.strip() or p_sec
        background = background_custom.strip() or p_bg

        logo_path: str | None = user.logo_path
        if logo and (logo.filename or "").strip():
            ct = logo.content_type or ""
            if ct not in ("image/png", "image/jpeg"):
                raise HTTPException(
                    status_code=400,
                    detail="Logo must be a PNG or JPEG image.",
                )
            contents = await logo.read()
            if len(contents) > 5 * 1024 * 1024:
                raise HTTPException(
                    status_code=400,
                    detail="Logo file is too large (max 5MB).",
                )
            ext = ".png" if ct == "image/png" else ".jpg"
            logo_dir = settings.storage_dir / "logos" / str(user.id)
            logo_dir.mkdir(parents=True, exist_ok=True)
            logo_file = logo_dir / f"logo{ext}"
            logo_file.write_bytes(contents)
            user.logo_path = str(logo_file)
            session.add(user)
            await session.commit()
            logo_path = str(logo_file)

        brand = BrandInputs(
            primary=primary, secondary=secondary, background=background,
            head_family=head_family, body_family=body_family,
            logo_path=logo_path,
            personality=personality,  # type: ignore[arg-type]
        )
        try:
            deck_row = await service.create_deck(
                user,
                brief=brief,
                deck_title=title or None,
                headline=headline or None,
                presenter=presenter.strip() or None,
                brand=brand,
            )
        except QuotaExceeded as e:
            return templates.TemplateResponse(
                request, "new_deck.html",
                {"user": user, "error": str(e), "presets": []},
                status_code=429,
            )
        return RedirectResponse(f"/app/d/{deck_row.id}", status_code=303)

    @app.get("/app/d/{deck_id}", response_class=HTMLResponse)
    async def deck_detail(
        request: Request,
        deck_id: int,
        user: Annotated[User, Depends(require_user)],
        session: Annotated[AsyncSession, Depends(get_session)],
    ):
        deck = await session.get(DeckRow, deck_id)
        if deck is None or deck.user_id != user.id:
            raise HTTPException(404)
        return templates.TemplateResponse(
            request, "deck_detail.html", {"user": user, "deck": deck}
        )

    @app.get("/app/d/{deck_id}/download")
    async def download_deck(
        deck_id: int,
        user: Annotated[User, Depends(require_user)],
        session: Annotated[AsyncSession, Depends(get_session)],
        service: Annotated[DeckService, Depends(get_deck_service)],
    ):
        deck = await session.get(DeckRow, deck_id)
        if deck is None or deck.user_id != user.id:
            raise HTTPException(404)
        watermark = user.plan != "pro"
        path = await service.render_pptx(deck, watermark=watermark)
        return FileResponse(
            path,
            media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
            filename=f"{deck.title}.pptx",
        )

    # ----- billing -----

    @app.post("/billing/checkout")
    async def billing_checkout(
        request: Request,
        user: Annotated[User, Depends(require_user)],
        session: Annotated[AsyncSession, Depends(get_session)],
        plan: Annotated[str, Form()] = "monthly",
    ):
        settings: Settings = request.app.state.settings
        if not settings.stripe_secret_key:
            raise HTTPException(503, "Billing not configured")

        price_id = (
            settings.stripe_price_id_pro_yearly
            if plan == "yearly"
            else settings.stripe_price_id_pro_monthly
        )
        if not price_id:
            raise HTTPException(503, "Price not configured")

        if not user.stripe_customer_id:
            customer = stripe.Customer.create(email=user.email)
            user.stripe_customer_id = customer.id
            session.add(user)
            await session.commit()

        checkout = stripe.checkout.Session.create(
            customer=user.stripe_customer_id,
            mode="subscription",
            line_items=[{"price": price_id, "quantity": 1}],
            success_url=f"{settings.base_url}/app?upgraded=1",
            cancel_url=f"{settings.base_url}/pricing",
        )
        return RedirectResponse(checkout.url, status_code=303)

    @app.post("/billing/webhook")
    async def billing_webhook(
        request: Request,
        session: Annotated[AsyncSession, Depends(get_session)],
    ):
        settings: Settings = request.app.state.settings
        if not settings.stripe_webhook_secret:
            raise HTTPException(503)

        payload = await request.body()
        sig = request.headers.get("stripe-signature", "")
        try:
            event = stripe.Webhook.construct_event(
                payload, sig, settings.stripe_webhook_secret
            )
        except (ValueError, stripe.SignatureVerificationError):
            raise HTTPException(400, "Invalid signature")

        if event["type"] in ("checkout.session.completed", "invoice.paid"):
            customer_id = event["data"]["object"].get("customer")
            if customer_id:
                result = await session.execute(
                    select(User).where(User.stripe_customer_id == customer_id)
                )
                user = result.scalar_one_or_none()
                if user:
                    user.plan = "pro"
                    session.add(user)
                    await session.commit()
                    log.info("user_upgraded", user_id=user.id)

        elif event["type"] in ("customer.subscription.deleted", "invoice.payment_failed"):
            customer_id = event["data"]["object"].get("customer")
            if customer_id:
                result = await session.execute(
                    select(User).where(User.stripe_customer_id == customer_id)
                )
                user = result.scalar_one_or_none()
                if user:
                    user.plan = "free"
                    session.add(user)
                    await session.commit()
                    log.info("user_downgraded", user_id=user.id)

        return {"received": True}


# Module-level app instance for `uvicorn deckforge.app:app`
app = create_app()
