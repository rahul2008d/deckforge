# Deckforge — Codebase Context for Cursor

**Read this entire file before executing any task in `CURSOR_TASKS.md`.** It explains the architecture, conventions, and gotchas so you can make informed edits.

## What this product is

Deckforge is a SaaS that generates professional-looking PowerPoint decks (.pptx files) from plain-text outlines. Users paste markdown, pick brand colors, and download a polished deck. Free tier is rule-based parsing (no AI); paid tier uses Claude to write the deck from a brief.

Target user: someone who doesn't know PowerPoint and just wants a deck that looks designed.

## The architectural backbone

Three layers, separated by hard contracts:

```
  User input (form / outline / brief)
         │
         ▼
  ┌─────────────────┐
  │  AI Layer       │  ai.py
  │  (parser or     │  Produces typed SlideIR objects.
  │  Claude)        │  Validated by Pydantic.
  └────────┬────────┘
           │ SlideIR (typed slide objects)
           ▼
  ┌─────────────────┐
  │  Theme Layer    │  theme.py
  │  Brand → tokens │  Deterministic: same input always
  │                 │  produces the same theme.
  └────────┬────────┘
           │ Theme (color, type, space, motion tokens)
           ▼
  ┌─────────────────┐
  │  Renderer       │  rendering/renderer.py
  │  Templates      │  rendering/templates_v2.py
  │  Primitives     │  rendering/templates_v2_rest.py
  │                 │  rendering/primitives.py
  └────────┬────────┘
           │ python-pptx slide
           ▼
       .pptx file
```

**The SlideIR contract is sacred.** AI output never directly touches the renderer. It's always validated against the Pydantic schema in `slide_ir.py` first. If you change the SlideIR schema, you must update both producers (ai.py) AND consumers (templates_v2*.py) AND verify the smoke test still renders.

## File-by-file map

```
src/deckforge/
├── __init__.py                  # package version
├── slide_ir.py                  # Pydantic schema for slides — the AI/render contract
├── theme.py                     # BrandInputs → Theme; deterministic token derivation
├── ai.py                        # DeterministicGenerator + AnthropicGenerator
├── service.py                   # DeckService — orchestrates generate → store → render
├── db.py                        # SQLModel tables (User, BrandPreset, Deck, GenerationLog)
├── database.py                  # Async engine + session factory
├── auth.py                      # argon2 password hashing + signed session cookies
├── settings.py                  # pydantic-settings (env vars)
├── app.py                       # FastAPI app — all HTTP routes
├── cli.py                       # `uv run deckforge` entry
├── assets/
│   ├── __init__.py              # exports pick_icon, render_icon_svg, ICONS, get_icon_path
│   ├── icons.py                 # ~50 Lucide SVG path strings + rasterizer
│   └── icon_map.py              # keyword → icon name rules (regex-based, ordered)
├── rendering/
│   ├── __init__.py              # exports Renderer, TEMPLATES
│   ├── renderer.py              # Renderer class + TEMPLATES dict (the registry)
│   ├── primitives.py            # drawing helpers: gradient, card, icon-circle, pill, etc.
│   ├── templates_v2.py          # TitleTemplate, BulletsTemplate, SingleStatTemplate
│   └── templates_v2_rest.py     # Agenda, Section, Comparison, Quote, ImageCaption,
│                                # Closing, Timeline (NEW), MetricsGrid (NEW)
└── web/
    ├── templates/               # Jinja2 HTML
    │   ├── base.html            # layout w/ topbar
    │   ├── landing.html         # marketing /
    │   ├── signup.html, login.html
    │   ├── dashboard.html       # /app
    │   ├── new_deck.html        # /app/new — THE form for deck generation
    │   ├── deck_detail.html     # /app/d/{id}
    │   └── pricing.html         # /pricing
    └── static/
        └── style.css            # all styling, no framework
tests/
├── smoke_render.py              # CI smoke — exercises full render pipeline
└── sandbox_smoke.py             # offline-only test (legacy)
storage/                          # generated .pptx files (gitignored)
data/                             # SQLite DB (gitignored)
```

## Conventions and gotchas

### Pydantic models in slide_ir.py

The slide types use Pydantic 2 with discriminated unions. Each slide has a `kind: Literal[...]` field that's used to pick the right model when parsing JSON. The `Slide` type is a union of all slide types:

```python
type Slide = (
    TitleSlide
    | AgendaSlideModel       # named with "Model" suffix to disambiguate from a bare class
    | SectionDividerSlide
    | BulletsSlide
    | SingleStatSlide
    | ComparisonSlide
    | QuoteSlide
    | ImageCaptionSlide
    | ClosingSlide
    | TimelineSlide          # added in v2
    | MetricsGridSlide       # added in v2
)
```

When adding a new slide type, you must:
1. Define the Pydantic model with a unique `kind` literal
2. Add it to the `Slide` union
3. Implement a Template class with a matching `archetype` attribute
4. Register it in `TEMPLATES` dict in `rendering/renderer.py`

### Python 3.13 type syntax

The codebase uses PEP 695 syntax: `type X = ...` for type aliases, not `TypeAlias`. Use `X | Y` for unions, not `Union[X, Y]`. Keep this consistent.

### Imports inside the package

Use **relative imports** within the package: `from ..slide_ir import Foo`, `from .primitives import bar`. Don't use absolute `from deckforge.x import y` inside src — it confuses uv's editable install in some cases.

### Pydantic Form parameters in FastAPI

The form route in `app.py` uses `Annotated[str, Form()]` parameters. When adding new form fields, declare them in the route signature. Don't try to parse the form body manually.

### Theme model: deterministic, no surprises

`Theme.from_brand(BrandInputs(...))` always produces the same Theme for the same inputs. This is by design — it lets us cache rendered slides and predict regeneration. Don't add randomness to theme derivation.

### Smoke test is the source of truth

`tests/smoke_render.py` exercises the full pipeline. After ANY change, run:

```bash
uv run python tests/smoke_render.py
open storage/smoke/all_archetypes.pptx
```

If the smoke test fails or the output looks broken, your change is wrong. Roll back.

### Path conventions

The smoke test was originally written with hardcoded `/home/claude/...` paths. They've been changed to `Path(__file__).parent.parent / "storage" / "smoke"`. If you write any new test or script that needs to find project files, use the same relative pattern. Never hardcode absolute paths.

### Icon system — deterministic, no AI

Icons are picked by `pick_icon(text)` in `assets/icon_map.py`. It's regex-based, rules ordered specific-to-general. When debugging "wrong icon picked," check the rule order in that file. The rule that matches first wins.

### CSS — no framework

`web/static/style.css` is hand-written, ~200 lines, uses CSS custom properties for theming. No Tailwind, no preprocessor. When adding styles, append to the end of the file with a comment block explaining what it's for.

### HTML — Jinja2 + minimal htmx

Forms are server-rendered with full page reloads. There's no SPA. Don't add JavaScript unless absolutely necessary; if you do, use vanilla JS and inline `<script>` tags in the relevant template. `htmx` is loaded but barely used so far.

## Common operations

### Add a slide archetype

1. Define Pydantic model in `slide_ir.py`
2. Add to `Slide` union
3. Write a `Template` class in `templates_v2_rest.py` (or new file if very different)
4. Register in `TEMPLATES` in `rendering/renderer.py`
5. Add a fixture to `smoke_render.py` and verify visually

### Add a form field

1. Edit `web/templates/new_deck.html`
2. Add `Annotated[str, Form()]` parameter to `create_deck` route in `app.py`
3. Pass through to `service.create_deck()` if needed
4. Update `service.py` signature to accept it
5. Update generators in `ai.py` if it affects generation

### Change a brand-related default

1. Edit `BrandInputs` defaults in `theme.py`
2. Edit `new_deck.html` form's default values to match
3. Edit any preset/example data in tests

### Edit a template's visual layout

1. Edit the relevant Template class in `templates_v2.py` or `templates_v2_rest.py`
2. All measurements are in inches. Slide is 13.333 × 7.5 (16:9)
3. Use helpers from `primitives.py` — don't call python-pptx directly unless you must
4. Run smoke test, open output, verify visually

## Things to never do

1. **Don't hardcode paths.** Use `Path(__file__)` relative resolution.
2. **Don't add a JS framework.** No React, no Vue, no Svelte. Jinja + htmx only.
3. **Don't add Tailwind.** Hand-written CSS only.
4. **Don't bypass Pydantic validation.** Every `Deck` object that reaches the renderer must have been validated.
5. **Don't edit `.pptx` files directly.** Always go through SlideIR + Theme + Renderer.
6. **Don't introduce randomness in theme derivation.** Same inputs → same outputs.
7. **Don't mix tabs and spaces.** This codebase uses 4-space indentation everywhere.
8. **Don't break the SlideIR schema without updating consumers.** AI generators, templates, web forms — all touch slide_ir.

## Verification commands you'll run constantly

```bash
# Verify imports
uv run python -c "from deckforge.rendering.renderer import TEMPLATES; print(list(TEMPLATES.keys()))"

# Run smoke test (full render pipeline)
uv run python tests/smoke_render.py

# Open the generated decks
open storage/smoke/all_archetypes.pptx
open storage/smoke/from_outline.pptx

# Boot the web app
uv run deckforge
# Then visit http://localhost:8000

# Type-check (optional, but catches real bugs)
uv run mypy src/

# Format
uv run ruff format src/ tests/
uv run ruff check src/ tests/
```

## When you finish a task

- Re-render the smoke test
- Open the generated .pptx to verify visually
- If anything looks broken, revert and report back
- Commit only when the task's acceptance criteria pass
