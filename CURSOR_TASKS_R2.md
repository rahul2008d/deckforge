# Deckforge — Round 2 Tasks (Cursor)

Read `CONTEXT.md` first if you haven't already. Same conventions as Round 1.

After each task: `uv run python tests/smoke_render.py`, open the .pptx, verify visually.

---

## Task 7b — Fix metric regex for word-units, add clock icon for time periods

**Files**: `src/deckforge/ai.py`, `src/deckforge/assets/icon_map.py`

**Why**: Two bugs from real-world testing.

**Bug 1**: An outline bullet `- 8 month payback period` got parsed as `value="8"`, `label="month payback period"`. The unit ("month") got stripped from the value. The regex only handles single-character units (`%`, `K`, `M`, `B`, `x`); doesn't handle word units like "month", "year", "day", "hour", "week".

**Bug 2**: The same metric card showed an empty fallback "circle" icon because `pick_icon("month payback period")` didn't match any rule. Need a `clock` rule for time-duration content.

**Fix 1** — in `src/deckforge/ai.py`, expand the `_METRIC_PATTERN` to capture an optional space-separated unit word:

```python
# OLD:
_METRIC_PATTERN = _re.compile(
    r"^[\$]?\d+(?:[.,]\d+)?(?:[%xKMB]|k|m|b)?(?=\s|$)",
    _re.IGNORECASE,
)

# NEW: match either single-char unit OR a space + word unit (months/years/etc.)
_METRIC_PATTERN = _re.compile(
    r"""
    ^                                # start
    [\$]?                            # optional $ prefix
    \d+(?:[.,]\d+)?                  # the number
    (?:                              # then ONE of:
        [%xKMB]                      #   single-char unit (%, x, K, M, B)
        |                            #   OR
        \s+                          #   space then
        (?:                          #     a known word-unit:
            month|months|mo
            |year|years|yr|yrs
            |day|days
            |week|weeks|wk
            |hour|hours|hr|hrs
            |minute|minutes|min
            |second|seconds|sec
            |quarter|quarters
        )
    )?                               # unit is optional
    (?=\s|$)                         # then whitespace or end
    """,
    _re.IGNORECASE | _re.VERBOSE,
)
```

After this change, `8 month payback period` will extract:
- value = `8 month`
- label = `payback period`

And `142% net retention` will still extract:
- value = `142%`
- label = `net retention`

And `$4.2M ARR` will still extract:
- value = `$4.2M`
- label = `ARR`

The existing `re.sub(r"^%\s*", "", label)` cleanup line should still run; no change there.

**Fix 2** — in `src/deckforge/assets/icon_map.py`, add this rule near the top of `_RULES` (after the retention/percent rule, before the org rules):

```python
# Time periods / durations (must run BEFORE generic time rule)
(r"\b(payback|duration|period|tenure|months?|years?|weeks?|days?|hours?)\b", "clock"),
```

Make sure the `payback|duration|period` keywords don't conflict with later rules. Test: `pick_icon("month payback period")` returns `"clock"`.

**Acceptance criteria**:
- Generate a deck with `## Metrics\n- 8 month payback period\n- 142% net retention\n- $1,840 contract value`
- Resulting metrics grid shows: `8 month` / `payback period`, `142%` / `net retention`, `$1,840` / `contract value`
- The "8 month" card has a clock icon (not a circle fallback)
- Smoke test passes

**File-level changes**: 2 files, ~15 lines

---

## Task 8 — Add presenter name field to new deck form

**Files**: `src/deckforge/web/templates/new_deck.html`, `src/deckforge/app.py`, `src/deckforge/service.py`, `src/deckforge/ai.py`

**Why**: The title slide template already supports a `presenter` field (e.g. "Jane Doe · CEO" appears at the bottom of the gradient block). It's just not exposed in the form, so every deck has a blank presenter line.

**Step 8.1** — In `src/deckforge/web/templates/new_deck.html`, add a "Presenter" field. Place it directly under the existing "Headline (optional)" field:

```html
<label>Headline (optional)
  <input type="text" name="headline" placeholder="A quarter that changed everything." maxlength="120">
</label>
<p class="fineprint">A short, sharp sentence for your title slide. If blank, we'll use your title above.</p>

<!-- ADD THIS NEW BLOCK: -->
<label>Presenter (optional)
  <input type="text" name="presenter" placeholder="Jane Doe · CEO" maxlength="80">
</label>
<p class="fineprint">Shows on the title slide. Format suggestion: "Name · Role".</p>
```

**Step 8.2** — In `src/deckforge/app.py`, the `create_deck` route, add a `presenter` form parameter:

```python
presenter: Annotated[str, Form()] = "",
```

And pass it through:

```python
deck_row = await service.create_deck(
    user, brief=brief, deck_title=title or None,
    headline=headline or None,
    presenter=presenter or None,    # NEW
    brand=brand,
)
```

**Step 8.3** — In `src/deckforge/service.py`, update `create_deck` signature to accept and forward presenter:

```python
async def create_deck(
    self,
    user: User,
    *,
    brief: str,
    deck_title: str | None,
    headline: str | None = None,
    presenter: str | None = None,    # NEW
    brand: BrandInputs,
) -> DeckRow:
    # ...
    deck_ir = await generator.generate(
        brief, deck_title=deck_title, headline=headline, presenter=presenter,
    )
```

**Step 8.4** — In `src/deckforge/ai.py`, both `DeterministicGenerator.generate` and `AnthropicGenerator.generate` need to accept `presenter` and use it on the title slide.

For `DeterministicGenerator`:

```python
async def generate(
    self, brief: str, *, deck_title: str | None = None,
    headline: str | None = None, presenter: str | None = None,    # NEW
) -> Deck:
    # ...
    # Where the title slide is constructed (both the synthetic-title
    # branch when headline is set AND the first-section branch when not),
    # add presenter:
    if headline:
        slides.append(
            TitleSlide(
                headline=headline,
                subtitle=None,
                eyebrow=deck_title if deck_title else None,
                presenter=presenter,    # NEW
            )
        )
    # ... and in the is_first branch:
    if is_first:
        slides.append(
            TitleSlide(
                headline=heading,
                subtitle=h1 if h1 and h1 != heading else None,
                eyebrow=deck_title if deck_title else None,
                presenter=presenter,    # NEW
            )
        )
```

For `AnthropicGenerator`, append to the prompt when presenter is set:

```python
if presenter:
    prompt = f"Title slide presenter line (use exactly): {presenter}\n\n{prompt}"
```

**Acceptance criteria**:
- Form has a new "Presenter" field below "Headline"
- Generate a deck with `Presenter: "Jane Doe · CEO"` — title slide shows "Jane Doe · CEO" at the bottom
- Generate a deck without a presenter — title slide doesn't show that line (existing behavior preserved)
- Smoke test passes

**File-level changes**: 4 files

---

## Task 9 — Logo upload, smooth embed in slides

**Files**: `src/deckforge/web/templates/new_deck.html`, `src/deckforge/app.py`, `src/deckforge/service.py`, `src/deckforge/db.py`, `src/deckforge/settings.py`

**Why**: Users need to upload their company logo and have it appear on every slide consistently. The renderer already supports `theme.logo_path` — see `_add_logo` calls in `templates_v2.py` and `templates_v2_rest.py`. We just need to (1) add a file upload to the form, (2) save it to disk, (3) flow the path into BrandInputs, (4) handle errors gracefully when no logo or bad image.

**Step 9.1** — Add a logo storage directory. In `src/deckforge/settings.py`, the existing `storage_dir` already exists. Confirm it does. Logos will live at `<storage_dir>/logos/<user_id>/<filename>`.

**Step 9.2** — In `src/deckforge/db.py`, add a column to `User` for their default logo path so they don't have to re-upload every time:

```python
class User(SQLModel, table=True):
    # ... existing fields ...
    logo_path: str | None = Field(default=None)    # NEW — relative path from storage_dir
```

Note: Since this is SQLite without Alembic, schema migrations on existing databases are manual. Run once after the change:

```bash
sqlite3 data/deckforge.db "ALTER TABLE user ADD COLUMN logo_path TEXT;"
```

(Cursor: include this command in your verification output. Do NOT run it programmatically — flag it for the user to run manually before the new code path executes.)

**Step 9.3** — In `src/deckforge/web/templates/new_deck.html`, add a file upload input. Place it inside the Brand fieldset, AFTER the personality dropdown:

```html
<label>Logo (optional)
  <input type="file" name="logo" accept="image/png,image/jpeg,image/svg+xml">
</label>
<p class="fineprint">PNG with transparent background works best. We'll show your logo in the corner of every content slide.</p>
{% if user.logo_path %}
  <p class="fineprint">Currently using your saved logo. Upload a new one to replace it, or leave blank to keep using it.</p>
{% endif %}
```

Also update the `<form>` opening tag to include `enctype="multipart/form-data"`:

```html
<form method="post" action="/app/new" enctype="multipart/form-data">
```

**Step 9.4** — In `src/deckforge/app.py`, the `create_deck` route, accept the file upload:

```python
from fastapi import UploadFile, File

@app.post("/app/new")
async def create_deck(
    request: Request,
    user: Annotated[User, Depends(require_user)],
    service: Annotated[DeckService, Depends(get_deck_service)],
    session: Annotated[AsyncSession, Depends(get_session)],   # add if not already there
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
    logo: Annotated[UploadFile | None, File()] = None,    # NEW
):
    # ... existing palette resolution ...
    
    # Handle logo upload
    settings: Settings = request.app.state.settings
    logo_path: str | None = user.logo_path  # default to user's saved logo
    
    if logo and logo.filename:
        # Validate
        if logo.content_type not in ("image/png", "image/jpeg", "image/svg+xml"):
            raise HTTPException(400, "Logo must be PNG, JPEG, or SVG")
        # Cap file size to 5MB
        contents = await logo.read()
        if len(contents) > 5 * 1024 * 1024:
            raise HTTPException(400, "Logo file is too large (max 5MB)")
        
        # Save to <storage_dir>/logos/<user_id>/logo<ext>
        from pathlib import Path
        ext = ".png" if logo.content_type == "image/png" else (".jpg" if logo.content_type == "image/jpeg" else ".svg")
        logo_dir = settings.storage_dir / "logos" / str(user.id)
        logo_dir.mkdir(parents=True, exist_ok=True)
        logo_file = logo_dir / f"logo{ext}"
        logo_file.write_bytes(contents)
        
        # Persist on user record so they don't have to re-upload
        user.logo_path = str(logo_file)
        session.add(user)
        await session.commit()
        logo_path = str(logo_file)
    
    brand = BrandInputs(
        primary=primary, secondary=secondary, background=background,
        head_family=head_family, body_family=body_family,
        logo_path=logo_path,    # NEW
        personality=personality,
    )
    # ... rest unchanged
```

**Step 9.5** — Verify `_add_logo` in renderer handles SVG gracefully. Currently in `src/deckforge/rendering/primitives.py`, `_add_logo` falls back silently on FileNotFoundError / OSError. SVG files might raise different errors via python-pptx. If python-pptx can't read SVG (it can't natively), the logo silently drops. That's fine for v1, but flag in the UI: "PNG with transparent background works best."

For now, add the SVG → PNG conversion as a separate follow-up task. v1: tell users to upload PNG/JPG, accept SVG in the form for the path-flow but skip rendering it (the existing try/except already handles this).

Actually, let's just restrict the form `accept=` to PNG and JPEG only:

```html
<input type="file" name="logo" accept="image/png,image/jpeg">
```

Drop SVG from the spec for now. Cleaner.

**Step 9.6** — Update the upload handler to only accept PNG/JPEG:

```python
if logo.content_type not in ("image/png", "image/jpeg"):
    raise HTTPException(400, "Logo must be a PNG or JPEG image")
```

**Acceptance criteria**:
- Form has a "Logo (optional)" file input below the personality dropdown
- Form has `enctype="multipart/form-data"`
- Uploading a PNG/JPEG saves it to `storage/logos/<user_id>/logo.png` (or `.jpg`)
- The user's `logo_path` column gets populated
- On the next deck generation, if no new logo is uploaded, the saved one is reused
- The generated deck shows the logo in the top-left corner of content slides (this is what the existing template code already does — confirm visually)
- Uploading a non-image file shows a 400 error message
- Smoke test passes
- Schema migration command (`sqlite3 ... ALTER TABLE`) is documented in your output for the user to run manually

**File-level changes**: 5 files. ~50 lines added.

**Manual step** required after applying:

```bash
sqlite3 data/deckforge.db "ALTER TABLE user ADD COLUMN logo_path TEXT;"
```

Cursor: do NOT run this command. Print it for the user.

---

## Verification — final round

After 7b, 8, 9:

1. Run smoke test: `uv run python tests/smoke_render.py`
2. Run the schema migration: `sqlite3 data/deckforge.db "ALTER TABLE user ADD COLUMN logo_path TEXT;"`
3. Reset quota: `sqlite3 data/deckforge.db "DELETE FROM generationlog;"`
4. Restart server: `uv run deckforge`
5. Upload a PNG logo at /app/new
6. Generate a test deck with the same Q1 outline as before, plus presenter name
7. Open the .pptx — every content slide should have the logo in the top-left, the title slide bottom shows the presenter name, the 8-month metric card has a clock icon
