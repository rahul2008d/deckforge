# Deckforge — Round 3 Tasks (Cursor)

Read CONTEXT.md if you haven't. Same conventions.

After each task: smoke test, render the test deck, verify visually.

---

## Task 10 — Diagnose and fix logo not appearing

**Why**: User uploaded a PNG logo through the form. File presumably saved (Task 9 is implemented). But the generated .pptx has no logo on any content slide.

**Step 10.1 — Verify the data path end-to-end**

Run a probe to find where the logo flow is breaking. From the project root:

```bash
# 1. Confirm the logo file actually got saved
ls -la storage/logos/*/

# 2. Confirm the user record has logo_path
sqlite3 data/deckforge.db "SELECT id, email, logo_path FROM user;"

# 3. Confirm a recent generated deck's stored theme has logo_path
sqlite3 data/deckforge.db "SELECT id, theme_json FROM deck ORDER BY id DESC LIMIT 1;" | grep -o "logo_path[^,}]*"
```

Report what each prints. If step 1 shows files, step 2 shows logo_path is set, step 3 shows logo_path in the theme JSON, then the data is flowing — the bug is in the renderer.

If any of those is empty, the bug is upstream (form → app.py → service → BrandInputs → Theme → DB). Trace from there.

**Step 10.2 — Verify the renderer actually calls _add_logo**

Find every Template class in `src/deckforge/rendering/templates_v2.py` and `templates_v2_rest.py`. For each one, check whether the `render` method calls `_add_logo` (or whatever the logo helper is named in `primitives.py`).

If `_add_logo` is missing from the templates, that's the bug. Look at primitives.py for the logo function — confirm it exists. If it doesn't exist, find any partial implementation. Report what you find.

If `_add_logo` exists but isn't called from templates, add one call in each template's render method right at the end (so logo overlays everything else). Skip on title and section divider templates — those have hero treatments and a logo would clutter.

Suggested implementation if missing — add to `primitives.py`:

```python
def add_logo(slide, logo_path, *, position="top-left", size=0.7):
    """Place a logo image on the slide at a corner.
    
    Silently no-ops if logo_path is None or the file doesn't load.
    """
    if not logo_path:
        return
    
    SLIDE_W = 13.333
    SLIDE_H = 7.5
    margin = 0.4
    
    if position == "top-left":
        x, y = margin, margin
    elif position == "top-right":
        x, y = SLIDE_W - size - margin, margin
    elif position == "bottom-left":
        x, y = margin, SLIDE_H - size - margin
    else:  # bottom-right
        x, y = SLIDE_W - size - margin, SLIDE_H - size - margin
    
    try:
        slide.shapes.add_picture(
            logo_path, Inches(x), Inches(y),
            height=Inches(size),  # height-locked, width auto from aspect
        )
    except (FileNotFoundError, OSError, Exception):
        # Don't crash the deck if logo is missing or unreadable
        pass
```

Then in each template (BulletsTemplate, MetricsGridTemplate, ComparisonTemplate, QuoteTemplate, ImageCaptionTemplate, AgendaTemplate, TimelineTemplate, SingleStatTemplate, ClosingTemplate — but NOT TitleTemplate, NOT SectionDividerTemplate), add at the end of `render`:

```python
if theme.logo_path:
    from .primitives import add_logo
    add_logo(slide, theme.logo_path, position="top-right", size=0.5)
```

(Place the `add_logo` import at the top of the file like the other primitives imports.)

**Step 10.3 — Test with a real upload**

After fixing:

```bash
# 1. Reset quota
sqlite3 data/deckforge.db "DELETE FROM generationlog;"

# 2. Restart the server
uv run deckforge
```

Generate a deck with a real PNG logo upload. Verify visually that the logo appears in the top-right corner of slides 2-8 (content slides), and NOT on slide 1 (title) or any section divider slides.

**Acceptance criteria**:
- Logo file at `storage/logos/<user_id>/logo.png` (or .jpg)
- Logo path stored in `user.logo_path`
- Logo path stored in deck's theme JSON
- Logo visible on every content slide (bullets, metrics_grid, comparison, quote, image_caption, agenda, timeline, single_stat, closing)
- Logo NOT visible on title slide or section divider slides
- Smoke test passes (smoke test should pass even without a logo, since logo_path is None there)

**File-level changes**: 1-3 files depending on what's missing

---

## Task 11 — Fix icon mapping regression: clock matched mobile app bullet

**Why**: After Task 7b added the clock rule with `weeks?` keyword, bullets like "Mobile app with offline mode, 47k downloads in week one" now match clock instead of smartphone — because "week" matches the clock rule before the mobile/smartphone rule has a chance to run.

**The fix**: In `src/deckforge/assets/icon_map.py`, the order matters. Specific product/object keywords (mobile, app) need to outrank ambient time keywords (week, day, month) when they cooccur.

But the cleanest fix is narrowing the clock rule. The ambient appearance of "week" or "day" in a non-time-context shouldn't claim the clock icon. Tighten:

```python
# OLD (too broad — matches "week" anywhere):
(r"\b(payback|duration|period|tenure|months?|years?|weeks?|days?|hours?)\b", "clock"),

# NEW: only match when the time word is the actual subject, not an adverb/aside.
# Heuristic: a time period as the noun usually appears at the start of a phrase
# OR after a number (e.g., "8 month payback period" — already caught by Task 7b's
# parser, so by the time we icon-pick the LABEL it's "payback period" not
# "8 month payback period")
(r"\b(payback period|payback|tenure|duration)\b", "clock"),
```

Drop the bare `months?|years?|weeks?|days?|hours?` — those are too aggressive. Keep only the multiword phrases and "tenure"/"duration" which are unambiguous time-period terms.

Test:
- `pick_icon("payback period")` → `clock` ✓
- `pick_icon("month payback period")` → `clock` (matches "payback period" inside) ✓
- `pick_icon("Mobile app with offline mode, 47k downloads in week one")` → `smartphone` (no longer hits clock; "mobile" or "app" wins) ✓

**Acceptance criteria**:
- Generate the Q1 outline used in testing.
- Slide 3 ("What we shipped") first card with "Mobile app..." should now show the smartphone icon (not clock).
- Slide 4 ("The unit economics") second card with "8 month payback period" should still show the clock icon.

**File-level changes**: 1 file, 1 line changed

---

## Task 12 — Make presenter line more prominent on title slide

**Why**: The current presenter line ("Jane Doe · CEO") renders in muted gray with tracked-out caps style at the bottom-left of the title slide. It's almost invisible. For board meetings and serious presentations, the presenter should be readable from across the room, not buried.

**The fix**: In `src/deckforge/rendering/templates_v2.py`, the `TitleTemplate.render` method has a block that renders the presenter. It currently uses `t.body_small` with `c.muted` color. Bump both:

```python
# Find this block in TitleTemplate.render:
if ir.presenter:
    add_text(
        slide, s.margin, SLIDE_H - 0.5, text_w, 0.4,
        ir.presenter,
        font=t.body_family, size=t.body_small, color=c.muted,
        tracking=200,
    )

# Replace with:
if ir.presenter:
    # Small accent dash above the presenter line for visual weight
    add_rect(slide, s.margin, SLIDE_H - 0.85, 0.4, 0.04, fill=c.primary)
    add_text(
        slide, s.margin, SLIDE_H - 0.7, text_w, 0.5,
        ir.presenter,
        font=t.body_family, size=t.body, color=c.on_background,
        bold=True, tracking=-5,
    )
```

This adds a small primary-color accent dash above the presenter line, makes the text larger (body instead of body_small), darker (on_background instead of muted), and bold. Pattern matches the attribution treatment in QuoteTemplate.

**Acceptance criteria**:
- Title slide with `presenter="Jane Doe · CEO"` shows the name in larger, darker, bold text with a primary-colored accent dash above it.
- Title slide without a presenter shows nothing in that area (existing behavior preserved).

**File-level changes**: 1 file, ~10 lines

---

## Verification

After Tasks 10, 11, 12:

1. `uv run python tests/smoke_render.py` — exit 0
2. Reset quota: `sqlite3 data/deckforge.db "DELETE FROM generationlog;"`
3. Restart: `uv run deckforge`
4. Upload a real PNG logo (any file works for testing)
5. Generate the Q1 deck with the same outline and presenter "Jane Doe · CEO"
6. Verify all three fixes by opening the .pptx
