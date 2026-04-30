"""AI layer — turn a user's plain-text outline into a validated Deck.

Two backends:

  - DeterministicGenerator: parses an outline by structure (headings, bullets)
    with no AI. Always available, free, predictable. Used for the free tier
    and as fallback when the AI service is down.

  - AnthropicGenerator: calls Claude with a strict system prompt that
    constrains output to our SlideIR schema. Used for the paid tier where
    the user gets AI-written copy from a short brief.

Both produce a `Deck` validated against our Pydantic schema. AI output that
fails validation gets one retry with the validation error fed back, then
raises. We never let unvalidated model output reach the renderer.
"""

from __future__ import annotations

import json
import re
from typing import Protocol

from pydantic import ValidationError

from .slide_ir import (
    AgendaItem,
    AgendaSlideModel,
    BulletsSlide,
    ClosingSlide,
    Deck,
    DeckMeta,
    Metric,
    MetricsGridSlide,
    SectionDividerSlide,
    SingleStatSlide,
    Slide,
    TitleSlide,
)


class Generator(Protocol):
    async def generate(
        self,
        brief: str,
        *,
        deck_title: str | None = None,
        headline: str | None = None,
        presenter: str | None = None,
    ) -> Deck: ...


# Leading metric token for deterministic stat / metrics-grid routing
_METRIC_PATTERN = re.compile(
    r"""
    ^                                # start
    [\$]?                            # optional $ prefix
    \d+(?:[.,]\d+)?                  # the number
    (?:                              # then ONE of:
        [%xKMB]                      # single-char unit (%, x, K, M, B)
        |k|m|b                       # compact suffix (12k, $4m)
        |                            # OR
        \s+                          # space then
        (?:                          # known word-unit:
            month|months|mo
            |year|years|yr|yrs
            |day|days
            |week|weeks|wk
            |hour|hours|hr|hrs
            |minute|minutes|min
            |second|seconds|sec
            |quarter|quarters
        )
    )?                               # unit optional
    (?=\s|$)                         # whitespace or end
    """,
    re.IGNORECASE | re.VERBOSE,
)


# ---------------------------------------------------------------------------
# Deterministic outline parser — no AI required
# ---------------------------------------------------------------------------


class DeterministicGenerator:
    """Parse a markdown-ish outline into a Deck.

    Convention:
      # Deck title
      ## Section / slide title
      - bullet
      - bullet

    We map to SlideIR archetypes by rules:
      - First H2 → TitleSlide (with H1 as subtitle if present), unless `headline`
        is set — then a synthetic title slide is prepended and every H2 is content.
      - H2 with no bullets → SectionDividerSlide
      - With 4+ content slides and no user `section` slides, synthetic section
        dividers are inserted for rhythm (groups of ~3).
      - H2 with 2-7 bullets → BulletsSlide
      - H2 whose bullets are all leading metrics (3–4) → MetricsGridSlide
      - H2 with a single metric bullet → SingleStatSlide
      - 'agenda' / 'overview' / 'contents' in title → AgendaSlide
      - Last H2 with 'thanks' / 'questions' / 'contact' / 'wrap' / similar sign-off → ClosingSlide
    """

    async def generate(
        self,
        brief: str,
        *,
        deck_title: str | None = None,
        headline: str | None = None,
        presenter: str | None = None,
    ) -> Deck:
        h1, sections = self._parse_outline(brief)
        title = deck_title or h1 or "Untitled"

        slides: list[Slide] = []
        section_count = 0

        if headline:
            slides.append(
                TitleSlide(
                    headline=headline,
                    subtitle=None,
                    eyebrow=deck_title if deck_title else None,
                    presenter=presenter,
                )
            )

        for i, (heading, bullets) in enumerate(sections):
            lower = heading.lower()
            is_first = i == 0 and not headline
            is_last = i == len(sections) - 1

            if is_first:
                slides.append(
                    TitleSlide(
                        headline=heading,
                        subtitle=h1 if h1 and h1 != heading else None,
                        eyebrow=deck_title if deck_title else None,
                        presenter=presenter,
                    )
                )
                continue

            if is_last and any(
                w in lower
                for w in (
                    "thank",
                    "question",
                    "contact",
                    "wrap",
                    "keep building",
                )
            ):
                contact: str | None = None
                cta_candidates: list[str] = []
                for b in bullets:
                    if "@" in b or b.startswith(("http://", "https://", "www.")):
                        contact = b
                    else:
                        cta_candidates.append(b)

                weak_headings = {
                    "wrap up",
                    "wrap-up",
                    "thanks",
                    "thank you",
                    "the end",
                    "questions",
                }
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

            if any(w in lower for w in ("agenda", "overview", "contents", "what we'll cover")):
                items = [
                    AgendaItem(title=b[:60], detail=None)
                    for b in bullets[:7]
                ]
                if len(items) >= 2:
                    slides.append(AgendaSlideModel(headline=heading, items=items))
                    continue
    # else: fall through to section/bullets logic below

            if not bullets:
                section_count += 1
                slides.append(
                    SectionDividerSlide(
                        number=f"{section_count:02d}",
                        title=heading,
                    )
                )
                continue

            # Default: bullets slide, but check for stat/metrics patterns first
            metrics_extracted = [self._extract_metric(b) for b in bullets]
            metric_count = sum(1 for m in metrics_extracted if m is not None)

            # All bullets are metrics → metrics grid (3-4 items)
            if metric_count >= 3 and metric_count == len(bullets) and 3 <= len(bullets) <= 4:
                metric_objs = [
                    Metric(value=v, label=l[:40])
                    for v, l in metrics_extracted
                    if v is not None
                ]
                slides.append(
                    MetricsGridSlide(headline=heading, metrics=metric_objs[:4])
                )
                continue

            # Single bullet that's a metric → single stat slide
            if metric_count == 1 and len(bullets) == 1:
                v, l = metrics_extracted[0]  # type: ignore[misc]
                slides.append(
                    SingleStatSlide(value=v, label=l[:80])
                )
                continue

            # Default: bullets slide, capped at 6
            slides.append(
                BulletsSlide(
                    headline=heading,
                    bullets=[b[:160] for b in bullets[:6]],
                )
            )

        # Always add a closing slide if the user didn't write one
        if not any(s.kind == "closing" for s in slides):
            slides.append(ClosingSlide(headline="Thank you"))

        slides = self._insert_section_dividers(slides, title)

        return Deck(meta=DeckMeta(title=title), slides=slides)

    @staticmethod
    def _parse_outline(text: str) -> tuple[str | None, list[tuple[str, list[str]]]]:
        h1: str | None = None
        sections: list[tuple[str, list[str]]] = []
        current_heading: str | None = None
        current_bullets: list[str] = []

        for raw_line in text.splitlines():
            line = raw_line.rstrip()
            if not line.strip():
                continue

            if line.startswith("# ") and h1 is None:
                h1 = line[2:].strip()
                continue

            h2 = re.match(r"^##\s+(.+)$", line)
            if h2:
                if current_heading is not None:
                    sections.append((current_heading, current_bullets))
                current_heading = h2.group(1).strip()
                current_bullets = []
                continue

            bullet = re.match(r"^[-*•]\s+(.+)$", line.strip())
            if bullet and current_heading is not None:
                current_bullets.append(bullet.group(1).strip())
                continue

            # Untagged paragraph under a heading → treat as bullet
            if current_heading is not None and not line.startswith("#"):
                current_bullets.append(line.strip())

        if current_heading is not None:
            sections.append((current_heading, current_bullets))

        # If user wrote no headings at all, treat each non-empty line as a slide
        if not sections and text.strip():
            for line in text.splitlines():
                line = line.strip()
                if line:
                    sections.append((line[:80], []))

        return h1, sections

    def _extract_metric(self, bullet: str) -> tuple[str, str] | None:
        """If the bullet starts with a metric, return (value, label).
        Otherwise None.
        """
        bullet = bullet.strip()
        match = _METRIC_PATTERN.match(bullet)
        if match:
            value_end = match.end()
            value = bullet[:value_end].strip()
            label = bullet[value_end:].strip()
            label = re.sub(r"^%\s*", "", label)
            label = re.sub(r"^(in |of |for |at )", "", label, flags=re.IGNORECASE)
            if 1 <= len(value) <= 10 and 3 <= len(label) <= 60:
                return value, label
        return None

    def _insert_section_dividers(self, slides: list[Slide], deck_title: str) -> list[Slide]:
        """Insert section dividers between content groups when the deck is long enough.

        Skip if the user already placed any `section` slides. Content slides are
        everything except title, closing, and section. With fewer than four
        content slides, return unchanged.
        """
        _ = deck_title
        if any(s.kind == "section" for s in slides):
            return slides

        def is_content(s: Slide) -> bool:
            return s.kind not in ("title", "closing", "section")

        contents = [s for s in slides if is_content(s)]
        if len(contents) < 4:
            return slides

        insert_before_k = set(range(3, len(contents), 3))
        out: list[Slide] = []
        k = 0
        opened = False
        for slide in slides:
            if is_content(slide):
                if not opened:
                    out.append(
                        SectionDividerSlide(
                            number="01",
                            title=(self._slide_headline(slide) or "Overview")[:60],
                        )
                    )
                    opened = True
                elif k in insert_before_k:
                    out.append(
                        SectionDividerSlide(
                            number="99",
                            title=(self._slide_headline(slide) or "Section")[:60],
                        )
                    )
                k += 1
            out.append(slide)

        n = 1
        for i, s in enumerate(out):
            if s.kind == "section":
                out[i] = s.model_copy(update={"number": f"{n:02d}"})
                n += 1
        return out

    @staticmethod
    def _slide_headline(slide: Slide) -> str | None:
        for attr in ("headline", "title", "label"):
            v = getattr(slide, attr, None)
            if isinstance(v, str) and v:
                return v
        return None


# ---------------------------------------------------------------------------
# Anthropic backend — Claude writes the deck from a short brief
# ---------------------------------------------------------------------------


SYSTEM_PROMPT = """You write presentation decks as JSON objects matching this schema.

Each slide has a "kind" field; valid kinds are:
  title, agenda, section, bullets, single_stat, comparison, quote, image_caption, closing

Schema (only include fields shown):
- title: {kind, headline, subtitle?, eyebrow?, presenter?}
- agenda: {kind, headline, items: [{title, detail?}]}  (2-7 items)
- section: {kind, number, title, blurb?}
- bullets: {kind, headline, bullets: [string]}  (1-6 bullets)
- single_stat: {kind, value, label, supporting?, attribution?: {text, url?}}
- comparison: {kind, headline, left: {title, points, accent?}, right: {...}, takeaway?}
- quote: {kind, quote, attribution, role?}
- image_caption: {kind, image: {path, alt?}, headline, body, image_side?}
- closing: {kind, headline, cta?, contact?}

Output ONLY a JSON object: {"meta": {"title": "..."}, "slides": [...]}

Rules:
- 6-12 slides total. Start with title, end with closing.
- Use `section` slides between major topic shifts (every 3-4 content slides).
- Prefer concrete language. No "leverage", "robust", "comprehensive", "unlock", "delve".
- Headlines under 100 chars. Bullets one sentence each.
- For investor/sales briefs, include at least one single_stat slide.
"""


class AnthropicGenerator:
    """Claude-backed generator. Requires ANTHROPIC_API_KEY."""

    def __init__(self, api_key: str, model: str = "claude-sonnet-4-6"):
        # Import lazily so the deterministic path works without anthropic installed
        from anthropic import AsyncAnthropic

        self._client = AsyncAnthropic(api_key=api_key)
        self._model = model

    async def generate(
        self,
        brief: str,
        *,
        deck_title: str | None = None,
        headline: str | None = None,
        presenter: str | None = None,
    ) -> Deck:
        prompt = brief
        if deck_title:
            prompt = f"Deck title: {deck_title}\n\n{prompt}"
        if headline:
            eyebrow_rule = (
                f'The title slide eyebrow must be exactly: "{deck_title}". '
                if deck_title
                else "The title slide must omit eyebrow (null). "
            )
            prompt = (
                "IMPORTANT: The markdown/outline below is BODY CONTENT ONLY. "
                "Every ## section (including the first) must become its own slide after the title slide — "
                "do NOT merge the first ## into the title slide or drop its bullets.\n"
                f'First JSON slide: kind "title", headline exactly {headline!r}, subtitle null, '
                f"{eyebrow_rule}"
                "Then emit one slide per ## section in document order.\n\n"
                + prompt
            )
        if presenter:
            prompt = f"Title slide presenter line (use exactly): {presenter}\n\n{prompt}"

        for attempt in range(2):
            response = await self._client.messages.create(
                model=self._model,
                max_tokens=4000,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": prompt}],
            )
            text = "".join(
                block.text for block in response.content if getattr(block, "type", None) == "text"
            )
            json_text = self._extract_json(text)
            try:
                return Deck.model_validate_json(json_text)
            except ValidationError as e:
                if attempt == 0:
                    prompt = (
                        f"{prompt}\n\nYour previous response failed validation:\n{e}\n"
                        f"Return corrected JSON only."
                    )
                    continue
                raise

        raise RuntimeError("unreachable")

    @staticmethod
    def _extract_json(text: str) -> str:
        # Strip markdown fences if present
        match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
        if match:
            return match.group(1)
        # Otherwise find the first {...} balanced span
        start = text.find("{")
        if start == -1:
            return text
        depth = 0
        for i, ch in enumerate(text[start:], start=start):
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return text[start : i + 1]
        return text[start:]


# ---------------------------------------------------------------------------
# Factory — pick a generator based on env
# ---------------------------------------------------------------------------


def make_generator(api_key: str | None) -> Generator:
    if api_key:
        return AnthropicGenerator(api_key)
    return DeterministicGenerator()


# Self-check — round-trip JSON sanity at import time in dev
def _selfcheck() -> None:
    sample = Deck(
        meta=DeckMeta(title="Test"),
        slides=[
            TitleSlide(headline="Hello"),
            ClosingSlide(headline="Thanks"),
        ],
    )
    Deck.model_validate_json(json.dumps(sample.model_dump(mode="json")))
