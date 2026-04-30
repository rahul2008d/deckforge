# Deckforge

Beautiful presentations from plain text. For people who don't know PowerPoint.

## What this is

A SaaS that turns a markdown outline into a polished, editable .pptx. The user provides their brand colors and fonts; we handle layout, hierarchy, type, and color. Free tier ships watermarked decks; Pro removes the watermark and uses Claude to write the deck from a short brief.

The core idea: AI generates and the editor edits a typed **SlideIR** (Slide Intermediate Representation), not PPTX directly. The PPTX is only emitted on download. This is why the output stays presentable while competitors' AI decks look fragile.

## Stack

- Python 3.13, uv
- FastAPI + uvicorn
- SQLModel + SQLite (Postgres-ready via DATABASE_URL)
- Pydantic for everything that crosses a boundary
- Jinja2 + htmx for the UI — no npm, no build step
- python-pptx + lxml for rendering
- argon2 password hashing, signed session cookies
- Stripe for billing
- Anthropic for Pro-tier AI; deterministic outline parser as fallback

## Layout

```
src/deckforge/
  slide_ir.py         Pydantic models — the AI/render contract
  theme.py            Brand → derived design tokens
  rendering/
    renderer.py       9 templates + Renderer (SlideIR + Theme → .pptx)
  ai.py               DeterministicGenerator + AnthropicGenerator
  service.py          DeckService — orchestration + quota
  db.py               SQLModel tables
  database.py         Async engine + sessions
  auth.py             argon2 + signed cookies
  settings.py         pydantic-settings
  app.py              FastAPI app, all routes
  cli.py              `uv run deckforge`
  web/
    templates/        Jinja2
    static/style.css
tests/
  smoke_render.py     CI smoke test (full env)
  sandbox_smoke.py    Offline smoke (no pydantic)
storage/              Generated .pptx files
data/                 SQLite database
```

## Run it

```bash
# Once
uv sync

# Optional: set env vars
cp .env.example .env
# edit .env to add ANTHROPIC_API_KEY, STRIPE_*, etc.

# Boot
uv run deckforge
# → http://localhost:8000
```

Without env vars, you get the deterministic outline parser and no billing. Sign up, paste an outline, get a deck. The whole flow works.

## Run the smoke test

```bash
uv run python tests/smoke_render.py
# → storage/smoke/all_archetypes.pptx
```

## How it makes money

- **Free**: 3 decks/month, you write the outline, watermarked .pptx, all 9 layouts.
- **Pro $12/mo (or $99/yr)**: 200 decks/month, Claude writes from a brief, watermark-free, unlimited brand presets.

That's the whole pricing page. No teams, no enterprise, no add-ons. Solo-founder simplicity.

## What's not built yet

- **Motion**. Hooks are in the Theme; recipes aren't implemented. PPTX motion needs OOXML below what python-pptx exposes. Plan a one-week spike for v0.2.
- **Image generation**. ImageCaptionTemplate accepts an `ImageRef` but nothing generates one yet. Wire up Replicate Flux when you have paying users.
- **Web editor**. After generation, users download and edit in PowerPoint. A "regenerate this slide" button is the highest-leverage v0.2 addition; full inline editing is v0.3+.
- **Brand kit deep path**. PDF brand-guideline ingestion is a Pro-tier killer feature for v0.3.
- **Slides export**. Same SlideIR + Theme, different emit. Ship after PPTX has paying users.

See `RUNBOOK.md` for deployment.
