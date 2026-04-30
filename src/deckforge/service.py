"""Deck service — the core business logic.

Orchestrates: brief → AI → SlideIR → store → render PPTX on demand.
Keeps the FastAPI route handlers thin: they parse forms, call the service,
return responses.
"""

from __future__ import annotations

import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

import structlog
from sqlalchemy import func, select
from sqlmodel.ext.asyncio.session import AsyncSession

from .ai import Generator
from .db import Deck as DeckRow, GenerationLog, User
from .rendering import Renderer
from .slide_ir import Deck as DeckIR
from .theme import BrandInputs, Theme

log = structlog.get_logger()


class QuotaExceeded(Exception):
    """Raised when a user has exceeded their monthly deck limit."""


class DeckService:
    def __init__(
        self,
        session: AsyncSession,
        generator: Generator,
        storage_dir: Path,
        free_limit: int,
        pro_limit: int,
    ):
        self._session = session
        self._generator = generator
        self._storage_dir = storage_dir
        self._free_limit = free_limit
        self._pro_limit = pro_limit

    async def check_quota(self, user: User) -> None:
        """Raise QuotaExceeded if the user has hit their monthly cap."""
        limit = self._pro_limit if user.plan == "pro" else self._free_limit
        since = datetime.now(UTC) - timedelta(days=30)

        result = await self._session.execute(
            select(func.count(GenerationLog.id))
            .where(GenerationLog.user_id == user.id)
            .where(GenerationLog.success.is_(True))
            .where(GenerationLog.created_at >= since)
        )
        used = result.scalar_one()
        if used >= limit:
            raise QuotaExceeded(
                f"Monthly limit reached ({used}/{limit}). Upgrade to Pro for more."
            )

    async def create_deck(
        self,
        user: User,
        *,
        brief: str,
        deck_title: str | None,
        headline: str | None = None,
        presenter: str | None = None,
        brand: BrandInputs,
    ) -> DeckRow:
        """Generate a deck from brief + brand. Persists slide IR + theme.

        ``brand.logo_path`` may reference the user's saved or newly uploaded logo file.
        """
        await self.check_quota(user)

        backend = "anthropic" if user.plan == "pro" else "deterministic"
        # Free users always get the deterministic backend; only paid users get AI
        # (this keeps inference cost off the free tier)
        if user.plan != "pro":
            from .ai import DeterministicGenerator
            generator: Generator = DeterministicGenerator()
            backend = "deterministic"
        else:
            generator = self._generator

        start = time.monotonic()
        try:
            deck_ir = await generator.generate(
                brief,
                deck_title=deck_title,
                headline=headline,
                presenter=presenter,
            )
            duration_ms = int((time.monotonic() - start) * 1000)
        except Exception as e:
            duration_ms = int((time.monotonic() - start) * 1000)
            self._session.add(
                GenerationLog(
                    user_id=user.id,  # type: ignore[arg-type]
                    backend=backend,
                    success=False,
                    duration_ms=duration_ms,
                    error=str(e)[:500],
                )
            )
            await self._session.commit()
            log.error("deck_generation_failed", user_id=user.id, error=str(e))
            raise

        theme = Theme.from_brand(brand)

        row = DeckRow(
            user_id=user.id,  # type: ignore[arg-type]
            title=deck_ir.meta.title,
            slide_ir=deck_ir.model_dump(mode="json"),
            theme=theme.model_dump(mode="json"),
            source_brief=brief,
        )
        self._session.add(row)
        await self._session.flush()

        self._session.add(
            GenerationLog(
                user_id=user.id,  # type: ignore[arg-type]
                deck_id=row.id,
                backend=backend,
                success=True,
                duration_ms=duration_ms,
            )
        )

        user.decks_generated += 1
        self._session.add(user)
        await self._session.commit()
        await self._session.refresh(row)

        log.info(
            "deck_created",
            user_id=user.id,
            deck_id=row.id,
            backend=backend,
            slides=len(deck_ir.slides),
            duration_ms=duration_ms,
        )
        return row

    async def render_pptx(self, deck_row: DeckRow, *, watermark: bool) -> Path:
        """Render the deck's stored SlideIR to a .pptx file."""
        deck_ir = DeckIR.model_validate(deck_row.slide_ir)
        theme = Theme.model_validate(deck_row.theme)

        out_dir = self._storage_dir / "decks" / str(deck_row.user_id)
        out_dir.mkdir(parents=True, exist_ok=True)
        suffix = "free" if watermark else "pro"
        out_path = out_dir / f"deck-{deck_row.id}-{suffix}.pptx"

        Renderer(theme, watermark=watermark).render(deck_ir, str(out_path))
        return out_path
