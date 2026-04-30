# Deckforge — Quality Fixes (Cursor Task List)

This document is for **Cursor's agent mode**. Open this file, then run each task in order using "Apply" or "Run task". Each task is atomic, self-contained, and has acceptance criteria you can verify by re-rendering the smoke test.

After each task, verify by running:

```bash
uv run python tests/smoke_render.py
open storage/smoke/all_archetypes.pptx
```

If a task makes the deck worse than before, `git diff` and revert that task's changes only. Then ping for help.

---

## Task 0 — Pre-flight (do this once before starting)

Before running any task:

```bash
git status                           # ensure clean working tree
git checkout -b quality-fixes        # work on a branch
```

---

## Task 1 — Replace Georgia serif headlines with Inter sans-serif

**File**: `src/deckforge/theme.py`

**Why**: Georgia is the visual signature of a 2008 corporate template. Modern SaaS decks (Linear, Stripe, Notion, Vercel) all use sans-serif headlines. Inter is the most widely-deployed SaaS UI font and renders well in PowerPoint on every platform.

**Change**: In the `BrandInputs` model, change the default values:

```python
# OLD:
head_family: str = "Calibri"
body_family: str = "Calibri"

# NEW:
head_family: str = "Inter"
body_family: str = "Inter"
```

Then in `Theme.from_brand`, after constructing the theme, **fall back gracefully** if Inter isn't available on the rendering machine. PowerPoint will substitute automatically, but we should explicitly request fallbacks. Update `TypeTokens` construction:

```python
type_tokens = TypeTokens(head_family=b.head_family, body_family=b.body_family)
```

stays the same — but in `templates_v2.py` and `templates_v2_rest.py`, the `font=t.head_family` argument flows through to python-pptx, which writes the font name into the .pptx. PowerPoint handles fallback chains via `+mj-lt` (theme major font), but for our use, just bundling Inter as the requested name is sufficient. PowerPoint will substitute Helvetica/Arial if Inter isn't installed locally.

**Acceptance criteria**:
- Re-render smoke test, open the title slide
- Headline ("Beautiful decks. Without PowerPoint.") should render in a sans-serif font, not serif
- If you have Inter installed (free at rsms.me/inter), it renders Inter; otherwise PowerPoint substitutes a system sans-serif

**File-level changes**: 1 file, 2 lines

---

## Task 2 — Remove font dropdown from new deck form

**File**: `src/deckforge/web/templates/new_deck.html`

**Why**: Users don't know which fonts work for SaaS decks. The current dropdown ("Georgia, Cambria, Calibri, Trebuchet MS, Arial Black, Palatino") all bias toward serif/legacy. Better to give them no choice and ship one good default than let them pick badly.

**Change**: Find the `<fieldset>` with `<legend>Brand</legend>` and the second `<div class="row">` containing the font selects. Replace the entire `Heading font` and `Body font` `<label>` blocks with a hidden input that locks the font:

```html
<!-- DELETE these two labels: -->
<!--
<label>Heading font
  <select name="head_family">
    <option>Georgia</option><option>Cambria</option>...
  </select>
</label>
<label>Body font
  <select name="body_family">
    <option>Calibri</option><option>Arial</option>...
  </select>
</label>
-->

<!-- REPLACE with locked defaults: -->
<input type="hidden" name="head_family" value="Inter">
<input type="hidden" name="body_family" value="Inter">
```

The `Personality` select stays where it is — that's the one fork users *should* make.

**Acceptance criteria**:
- Reload `/app/new` in the browser
- The form has no font selectors visible
- Generated decks all use Inter
- The first `<div class="row">` (color pickers) is the only row in the brand fieldset

**File-level changes**: 1 file, ~12 lines deleted + 2 lines added

---

## Task 3 — Replace color hex inputs with curated palette picker

**File**: `src/deckforge/web/templates/new_deck.html` and `src/deckforge/web/static/style.css`

**Why**: Users pick bad colors (the dark forest green that prompted this fix is the canonical example). Curated palettes engineered for the v2 templates eliminate the failure mode. Power users get an "advanced" toggle.

**Step 3.1**: In `new_deck.html`, replace the existing color inputs (`primary`, `secondary`, `background` text inputs) with a palette picker. Find this section:

```html
<div class="row">
  <label>Primary color <input type="text" name="primary" value="1E2761" ...></label>
  <label>Secondary color <input type="text" name="secondary" value="CADCFC" ...></label>
  <label>Background color <input type="text" name="background" value="FFFFFF" ...></label>
</div>
```

Replace with:

```html
<div class="palette-grid" role="radiogroup" aria-label="Color palette">
  <label class="palette-option">
    <input type="radio" name="palette" value="indigo" checked>
    <span class="swatches">
      <span style="background:#6366F1"></span>
      <span style="background:#EC4899"></span>
    </span>
    <span class="palette-name">Indigo + Pink</span>
  </label>
  <label class="palette-option">
    <input type="radio" name="palette" value="purple">
    <span class="swatches">
      <span style="background:#7C3AED"></span>
      <span style="background:#06B6D4"></span>
    </span>
    <span class="palette-name">Purple + Cyan</span>
  </label>
  <label class="palette-option">
    <input type="radio" name="palette" value="orange">
    <span class="swatches">
      <span style="background:#F97316"></span>
      <span style="background:#FACC15"></span>
    </span>
    <span class="palette-name">Sunset</span>
  </label>
  <label class="palette-option">
    <input type="radio" name="palette" value="teal">
    <span class="swatches">
      <span style="background:#14B8A6"></span>
      <span style="background:#3B82F6"></span>
    </span>
    <span class="palette-name">Teal + Blue</span>
  </label>
  <label class="palette-option">
    <input type="radio" name="palette" value="rose">
    <span class="swatches">
      <span style="background:#E11D48"></span>
      <span style="background:#F59E0B"></span>
    </span>
    <span class="palette-name">Rose + Amber</span>
  </label>
  <label class="palette-option">
    <input type="radio" name="palette" value="black">
    <span class="swatches">
      <span style="background:#000000"></span>
      <span style="background:#6366F1"></span>
    </span>
    <span class="palette-name">Vercel Black</span>
  </label>
  <label class="palette-option">
    <input type="radio" name="palette" value="forest">
    <span class="swatches">
      <span style="background:#059669"></span>
      <span style="background:#10B981"></span>
    </span>
    <span class="palette-name">Forest</span>
  </label>
  <label class="palette-option">
    <input type="radio" name="palette" value="slate">
    <span class="swatches">
      <span style="background:#475569"></span>
      <span style="background:#0EA5E9"></span>
    </span>
    <span class="palette-name">Corporate Slate</span>
  </label>
</div>

<details class="advanced">
  <summary>Use custom hex colors</summary>
  <div class="row">
    <label>Primary <input type="text" name="primary_custom" pattern="[0-9A-Fa-f]{6}" placeholder="6366F1"></label>
    <label>Secondary <input type="text" name="secondary_custom" pattern="[0-9A-Fa-f]{6}" placeholder="EC4899"></label>
    <label>Background <input type="text" name="background_custom" pattern="[0-9A-Fa-f]{6}" placeholder="FAFAFA"></label>
  </div>
  <p class="fineprint">Leave blank to use the selected palette above.</p>
</details>
```

**Step 3.2**: Add CSS to `style.css` (append to the end):

```css
/* Palette picker */
.palette-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 0.6rem;
  margin: 0.5rem 0 1rem;
}
@media (max-width: 720px) { .palette-grid { grid-template-columns: repeat(2, 1fr); } }

.palette-option {
  display: block;
  cursor: pointer;
  padding: 0.6rem;
  border: 2px solid var(--rule);
  border-radius: var(--radius);
  transition: border-color 0.15s, transform 0.05s;
  margin: 0;  /* override the form label margin */
}
.palette-option:hover { border-color: var(--fg-muted); }
.palette-option input { position: absolute; opacity: 0; pointer-events: none; }
.palette-option:has(input:checked) { border-color: var(--primary); border-width: 2px; }

.palette-option .swatches {
  display: flex;
  height: 2rem;
  border-radius: 4px;
  overflow: hidden;
  margin-bottom: 0.4rem;
}
.palette-option .swatches > span { flex: 1; display: block; }

.palette-option .palette-name {
  display: block;
  font-size: 0.85rem;
  font-weight: 500;
  text-align: center;
  color: var(--fg);
}

.advanced {
  margin-top: 0.5rem;
  padding: 0.6rem 0.8rem;
  border: 1px solid var(--rule);
  border-radius: var(--radius);
  background: var(--surface);
}
.advanced summary { cursor: pointer; font-size: 0.9rem; color: var(--fg-muted); }
.advanced[open] summary { margin-bottom: 0.6rem; }
```

**Step 3.3**: Update the route handler in `src/deckforge/app.py` to translate palette names to hex. Find the `create_deck` route (POST /app/new) and update the form parameter handling:

```python
# REPLACE the existing primary/secondary/background Form parameters:
@app.post("/app/new")
async def create_deck(
    request: Request,
    user: Annotated[User, Depends(require_user)],
    service: Annotated[DeckService, Depends(get_deck_service)],
    brief: Annotated[str, Form()],
    title: Annotated[str, Form()] = "",
    palette: Annotated[str, Form()] = "indigo",
    primary_custom: Annotated[str, Form()] = "",
    secondary_custom: Annotated[str, Form()] = "",
    background_custom: Annotated[str, Form()] = "",
    head_family: Annotated[str, Form()] = "Inter",
    body_family: Annotated[str, Form()] = "Inter",
    personality: Annotated[str, Form()] = "energetic_startup",
):
    # Resolve palette → hex; custom hex overrides palette if provided
    PALETTES = {
        "indigo":  ("6366F1", "EC4899", "FAFAFA"),
        "purple":  ("7C3AED", "06B6D4", "FAFAFA"),
        "orange":  ("F97316", "FACC15", "FAFAFA"),
        "teal":    ("14B8A6", "3B82F6", "FAFAFA"),
        "rose":    ("E11D48", "F59E0B", "FAFAFA"),
        "black":   ("000000", "6366F1", "FAFAFA"),
        "forest":  ("059669", "10B981", "FAFAFA"),
        "slate":   ("475569", "0EA5E9", "FAFAFA"),
    }
    p_pri, p_sec, p_bg = PALETTES.get(palette, PALETTES["indigo"])
    primary = primary_custom.strip() or p_pri
    secondary = secondary_custom.strip() or p_sec
    background = background_custom.strip() or p_bg

    brand = BrandInputs(
        primary=primary, secondary=secondary, background=background,
        head_family=head_family, body_family=body_family,
        personality=personality,
    )
    # ... rest of function unchanged
```

Also update the default `personality` from `confident_corporate` to `energetic_startup` since that's what the visual system is tuned for.

**Acceptance criteria**:
- Reload `/app/new`. You see 8 color palette swatches in a 4-column grid (or 2 columns on mobile)
- Indigo + Pink is selected by default (visible blue border)
- Click another palette: blue border moves to it
- An "Use custom hex colors" details element below the palette grid; expanding shows three text inputs
- Submit form without entering custom hex: deck uses the selected palette
- Submit with custom hex filled: deck uses the custom values

**File-level changes**: 3 files (HTML, CSS, Python route)

---

## Task 4 — Add a "Headline" field to the new deck form

**Files**: `src/deckforge/web/templates/new_deck.html`, `src/deckforge/app.py`, `src/deckforge/ai.py`

**Why**: Currently the parser uses the user's first markdown heading as the title slide ("Welcome to Q4" → became the title). Real title slides need crafted headlines like "A quarter that changed everything." Add an optional Headline field; when present, override the parser's title slide with it.

**Step 4.1**: In `new_deck.html`, after the existing `<label>Title (optional)` block, add:

```html
<label>Headline (optional)
  <input type="text" name="headline" placeholder="A quarter that changed everything." maxlength="120">
</label>
<p class="fineprint">A short, sharp sentence for your title slide. If blank, we'll use your title above.</p>
```

**Step 4.2**: In `app.py`, the `create_deck` route, add `headline` parameter:

```python
headline: Annotated[str, Form()] = "",
```

And pass it through to the service:

```python
deck_row = await service.create_deck(
    user, brief=brief, deck_title=title or None,
    headline=headline or None,
    brand=brand,
)
```

**Step 4.3**: In `service.py`, update `create_deck` signature:

```python
async def create_deck(
    self,
    user: User,
    *,
    brief: str,
    deck_title: str | None,
    headline: str | None = None,
    brand: BrandInputs,
) -> DeckRow:
    # ...
    deck_ir = await generator.generate(brief, deck_title=deck_title, headline=headline)
```

**Step 4.4**: In `ai.py`, update both `DeterministicGenerator.generate` and `AnthropicGenerator.generate` to accept `headline` and use it for the title slide. For `DeterministicGenerator`, in the existing logic where `TitleSlide` is built (look for `is_first` branch), use the explicit headline if provided:

```python
async def generate(
    self, brief: str, *, deck_title: str | None = None, headline: str | None = None,
) -> Deck:
    # ...
    if is_first:
        slides.append(
            TitleSlide(
                headline=headline or heading,           # use explicit headline if given
                subtitle=h1 if h1 and h1 != heading else (heading if headline else None),
                eyebrow=deck_title if deck_title else None,
            )
        )
        continue
```

For `AnthropicGenerator`, prepend the headline to the prompt so Claude uses it:

```python
prompt = brief
if deck_title:
    prompt = f"Deck title: {deck_title}\n\n{prompt}"
if headline:
    prompt = f"Title slide headline (use exactly): {headline}\n\n{prompt}"
```

**Acceptance criteria**:
- Form has a new "Headline" field above the brief
- Generate a deck with `Title: "Q4 Review"`, `Headline: "A quarter that changed everything."`, brief contains an outline
- The first slide of the resulting deck shows "A quarter that changed everything." as the big headline, "Q4 Review" as the eyebrow

**File-level changes**: 4 files

---

## Task 5 — Detect numeric content and route to single-stat / metrics-grid

**File**: `src/deckforge/ai.py`

**Why**: The deterministic parser currently makes everything a bullets slide. When the user writes `Revenue grew 47% quarter-over-quarter`, that's a stat slide, not a bullet. When they write 3-4 numbers in a row, that's a metrics grid. Right now the v2 templates exist but the free-tier parser never produces those slide types.

**Change**: In `DeterministicGenerator._parse_outline` add detection for numeric content. After the existing parsing logic, add a post-processing pass that examines each section and decides whether it should become a stat or metrics slide instead of a bullets slide.

Add this method to `DeterministicGenerator`:

```python
import re as _re

# Regex matches a "metric-like" string: optional currency, number, optional unit
# e.g. "$4.2M", "47%", "12k downloads", "3.2x", "142%"
_METRIC_PATTERN = _re.compile(
    r"^[\$]?(\d+(?:[.,]\d+)?)([%xKMB]|k|m|b)?\b",
    _re.IGNORECASE,
)


def _extract_metric(self, bullet: str) -> tuple[str, str] | None:
    """If the bullet starts with a metric, return (value, label).
    Otherwise None.
    """
    bullet = bullet.strip()
    # Try a leading metric pattern: "$4.2M ARR", "47% growth", "12k downloads"
    match = _METRIC_PATTERN.match(bullet)
    if match:
        value_end = match.end()
        # Re-extract the full value including symbols/units, not just the number
        value = bullet[:value_end].strip()
        label = bullet[value_end:].strip()
        # Strip common connector words from start of label
        label = _re.sub(r"^(in |of |for |at )", "", label, flags=_re.IGNORECASE)
        if 1 <= len(value) <= 10 and 3 <= len(label) <= 60:
            return value, label
    return None
```

Then update the section-handling logic. Find the branch that creates `BulletsSlide` (look for `# Default: bullets slide` comment) and replace with:

```python
# Default: bullets slide, but check for stat/metrics patterns first
metrics_extracted = [self._extract_metric(b) for b in bullets]
metric_count = sum(1 for m in metrics_extracted if m is not None)

# All bullets are metrics → metrics grid (3-4 items)
if metric_count >= 3 and metric_count == len(bullets) and 3 <= len(bullets) <= 4:
    metric_objs = [
        Metric(value=v, label=l)
        for v, l in metrics_extracted if v is not None
    ]
    slides.append(
        MetricsGridSlide(headline=heading, metrics=metric_objs[:4])
    )
    continue

# Single bullet that's a metric → single stat slide
if metric_count == 1 and len(bullets) == 1:
    v, l = metrics_extracted[0]  # type: ignore[misc]
    slides.append(
        SingleStatSlide(value=v, label=l)
    )
    continue

# Default: bullets slide, capped at 6
slides.append(
    BulletsSlide(
        headline=heading,
        bullets=[b[:160] for b in bullets[:6]],
    )
)
```

You'll also need to add the imports at the top of `ai.py`:

```python
from .slide_ir import (
    AgendaItem,
    AgendaSlideModel,
    BulletsSlide,
    ClosingSlide,
    Deck,
    DeckMeta,
    Metric,                    # ADD
    MetricsGridSlide,          # ADD
    SectionDividerSlide,
    SingleStatSlide,           # ADD
    Slide,
    TitleSlide,
)
```

**Acceptance criteria**:
- Outline with `## The numbers` followed by `- $4.2M ARR\n- 142% net retention\n- 340 customers` produces a metrics_grid slide, not bullets
- Outline with `## Revenue` followed by `- $4.2M ARR, growing 47% QoQ` produces a single_stat slide
- Outline with `## Wins` followed by mixed bullets (some metrics, some not) still produces a bullets slide
- Re-render smoke and check `from_outline.pptx`

**File-level changes**: 1 file, ~30 lines added

---

## Task 6 — Closing slide should use only the first bullet, not dump all of them

**File**: `src/deckforge/ai.py`

**Why**: User wrote `## Wrap up\n- Questions\n- See you in January` and the parser put both bullets on the closing slide. Closing should be one focused message + one optional contact line, not a dumped list.

**Change**: Find the closing branch (look for `is_last and any(w in lower for w in ("thank", "question"))`). The current code:

```python
slides.append(
    ClosingSlide(
        headline=heading,
        cta=bullets[0] if bullets else None,
        contact=bullets[1] if len(bullets) > 1 else None,
    )
)
```

This is mostly right, but the headline is taking the section title literally ("Wrap up" → headline). Make it a more confident closing by using the first bullet as the headline if it sounds like a CTA:

```python
if is_last and any(w in lower for w in ("thank", "question", "contact", "wrap")):
    # Decide what to put where:
    # - Headline: the most CTA-like content we can find
    # - CTA: secondary message
    # - Contact: anything that looks like an email or URL
    contact: str | None = None
    cta_candidates: list[str] = []
    for b in bullets:
        if "@" in b or b.startswith(("http://", "https://", "www.")):
            contact = b
        else:
            cta_candidates.append(b)

    # If the section heading is just "Wrap up" / "Thanks", pick a stronger headline
    weak_headings = {"wrap up", "wrap-up", "thanks", "thank you", "the end", "questions"}
    if heading.lower() in weak_headings and cta_candidates:
        slides.append(
            ClosingSlide(
                headline=cta_candidates[0],
                cta=cta_candidates[1] if len(cta_candidates) > 1 else None,
                contact=contact,
            )
        )
    else:
        slides.append(
            ClosingSlide(
                headline=heading,
                cta=cta_candidates[0] if cta_candidates else None,
                contact=contact,
            )
        )
    continue
```

**Acceptance criteria**:
- Outline ending with `## Wrap up\n- See you in January\n- jane@company.com` produces:
  - Closing slide headline = "See you in January"
  - Contact = "jane@company.com"
  - No "Wrap up" anywhere on the slide
- Outline ending with `## Let's keep building\n- jane@company.com` produces:
  - Closing slide headline = "Let's keep building"
  - Contact = "jane@company.com"

**File-level changes**: 1 file, ~25 lines

---

## Task 7 — Insert section dividers automatically when deck has 4+ content blocks

**File**: `src/deckforge/ai.py`

**Why**: A 5-slide deck with no rhythm reads like a memo. Section dividers are the cinematic moments — they make a deck feel like a presentation. The deterministic parser only emits a section divider when the user explicitly writes a heading with no bullets. Most users don't think to do that.

**Change**: In `DeterministicGenerator.generate`, after the slides list is built but before adding the closing slide, post-process to insert section dividers between thematic groups.

Add a helper method:

```python
def _insert_section_dividers(self, slides: list[Slide], deck_title: str) -> list[Slide]:
    """Insert section dividers between content groups when the deck is long enough.

    Rule: if there are 4+ content slides between title and closing, insert a
    section divider before every 2-3 content slides. Skip if user already
    placed section dividers.
    """
    # Skip if user already has section slides
    if any(s.kind == "section" for s in slides):
        return slides

    # Identify positions of content slides (not title, not closing)
    content_indices = [
        i for i, s in enumerate(slides)
        if s.kind not in ("title", "closing", "section")
    ]
    if len(content_indices) < 4:
        return slides

    # Group every ~3 content slides; insert a divider before each group after the first
    result: list[Slide] = []
    section_num = 0
    content_seen = 0

    for i, slide in enumerate(slides):
        is_content = slide.kind not in ("title", "closing", "section")
        if is_content:
            # Insert divider before this slide if it's the start of a new group
            if content_seen > 0 and content_seen % 3 == 0:
                section_num += 1
                # Generate a section title from the upcoming slide's headline
                upcoming_title = self._slide_headline(slide) or f"Part {section_num + 1}"
                result.append(
                    SectionDividerSlide(
                        number=f"{section_num + 1:02d}",
                        title=upcoming_title[:60],
                    )
                )
            content_seen += 1

        # Always add the original slide
        result.append(slide)

    # Insert opening divider before first content slide if we added any later dividers
    if section_num > 0 and content_indices:
        first_content = content_indices[0]
        first_headline = self._slide_headline(slides[first_content]) or "Overview"
        result.insert(
            first_content,  # before first content slide (after title)
            SectionDividerSlide(number="01", title=first_headline[:60]),
        )

    return result


@staticmethod
def _slide_headline(slide: Slide) -> str | None:
    """Best-effort headline extraction from any slide kind."""
    for attr in ("headline", "title", "label"):
        v = getattr(slide, attr, None)
        if isinstance(v, str) and v:
            return v
    return None
```

Then in `generate`, before the closing fallback:

```python
# Always add a closing slide if the user didn't write one
if not any(s.kind == "closing" for s in slides):
    slides.append(ClosingSlide(headline="Thank you"))

# NEW: Insert section dividers for rhythm
slides = self._insert_section_dividers(slides, title)

return Deck(meta=DeckMeta(title=title), slides=slides)
```

**Acceptance criteria**:
- Outline with 5 content sections (no explicit dividers) produces a deck with 2-3 section divider slides interleaved
- Outline with 2 content sections produces no auto-inserted dividers
- Outline that already has user-written section dividers (`## A heading with no bullets`) doesn't get *additional* auto-inserted ones

**File-level changes**: 1 file, ~50 lines added

---

## Final verification

After all tasks complete, run:

```bash
uv run python tests/smoke_render.py
open storage/smoke/all_archetypes.pptx
open storage/smoke/from_outline.pptx
```

Then start the server and try the full web flow:

```bash
uv run deckforge
# In browser: localhost:8000 → sign in → /app/new
```

Use this test outline to verify all 7 tasks worked together:

```markdown
# Q4 strategic review

## Welcome to Q4
- We hit our biggest milestones yet

## The numbers
- $4.2M ARR
- 142% net retention
- 340 customers
- 1.8% churn

## What we shipped
- Mobile app v2 with 12k downloads
- New onboarding cut time-to-value in half
- Enterprise SSO, SAML, SCIM all live

## What we learned
- Pricing changes hurt more than expected
- Activation matters more than acquisition
- Support tickets are leading indicators

## Heading into Q1
- Launch enterprise tier in March
- Hire two engineers for the platform
- Begin SOC 2 Type II audit
- Annual planning offsite first week of February

## Let's keep building
- See you in January
- jane@company.com
```

Headline: `A quarter that changed everything.`

The resulting deck should have:
- A modern sans-serif title slide reading "A quarter that changed everything." with "Q4 strategic review" as eyebrow
- A metrics grid slide for "The numbers" with all 4 stats as cards
- Auto-inserted section dividers between thematic groups
- A 4-bullet 2x2 card grid for "What we shipped" and "What we learned"
- A 4-bullet 2x2 card grid for "Heading into Q1"
- A closing slide with "See you in January" as the headline and "jane@company.com" as the contact pill

Take a screenshot of slide 1 and slide 4 (metrics grid) — those are the two slides that prove the upgrade landed.

---

## If something breaks

```bash
git diff                              # see what changed
git stash                             # set aside changes temporarily
uv run python tests/smoke_render.py   # verify clean state still works
git stash pop                         # restore changes
```

Or revert one task at a time with `git checkout HEAD -- <file>` and pick which to retry.

When you're happy:

```bash
git add -A
git commit -m "Quality fixes: modern typography, palette picker, smarter parser"
```
