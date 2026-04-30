"""Smoke test — render a deck that exercises every archetype.

Uses the deterministic generator + renderer to produce a real .pptx.
This is what runs in CI to catch geometry regressions.
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from deckforge.ai import DeterministicGenerator
from deckforge.rendering import Renderer
from deckforge.slide_ir import (
    AgendaItem,
    AgendaSlideModel,
    Attribution,
    BulletsSlide,
    ClosingSlide,
    ComparisonItem,
    ComparisonSlide,
    Deck,
    DeckMeta,
    QuoteSlide,
    SectionDividerSlide,
    SingleStatSlide,
    TitleSlide,
)
from deckforge.theme import BrandInputs, Theme


def build_full_deck() -> Deck:
    """A deck with one of each archetype (skipping image_caption since we
    don't have image assets in this smoke test)."""
    return Deck(
        meta=DeckMeta(title="Deckforge — every archetype"),
        slides=[
            TitleSlide(
                eyebrow="Q4 2026",
                headline="Beautiful decks. Without PowerPoint.",
                subtitle="A unified rendering engine that turns plain text into polished presentations.",
                presenter="Deckforge",
            ),
            AgendaSlideModel(
                headline="What we'll cover",
                items=[
                    AgendaItem(title="The problem", detail="Why decks are still painful to make"),
                    AgendaItem(title="Our approach", detail="Typed slide IR, deterministic theming"),
                    AgendaItem(title="The numbers", detail="Where we are, where we're going"),
                    AgendaItem(title="What's next", detail="Roadmap and open questions"),
                ],
            ),
            SectionDividerSlide(
                number="01",
                title="The problem with PowerPoint",
                blurb="Most people don't know design systems. They just want a deck that looks like someone cared.",
            ),
            BulletsSlide(
                headline="Three things that make decks bad",
                bullets=[
                    "Every slide is built from scratch with no shared system",
                    "Stock templates impose their visual identity on your content",
                    "AI generators produce slop because they edit the file format directly",
                ],
                supporting="The fix is to separate content from layout from theme.",
            ),
            SingleStatSlide(
                value="9",
                label="archetypes that cover 90% of real decks",
                supporting=(
                    "Title, agenda, section divider, bullets, single stat, comparison, "
                    "quote, image with caption, closing. Most users never need more."
                ),
                attribution=Attribution(text="Deckforge research, 2026"),
            ),
            ComparisonSlide(
                headline="Why our output beats template-based generators",
                left=ComparisonItem(
                    title="Template generators",
                    points=[
                        "Edit PPTX files directly, fragile output",
                        "Hundreds of templates, inconsistent quality",
                        "Brand kit imposed onto a fixed visual system",
                    ],
                ),
                right=ComparisonItem(
                    title="Deckforge",
                    points=[
                        "Typed SlideIR — content separated from format",
                        "Nine archetypes, every one tuned",
                        "Theme tokens deterministically derived from your brand",
                    ],
                    accent=True,
                ),
                takeaway="Same content, completely different output quality.",
            ),
            QuoteSlide(
                quote=(
                    "I just want a deck that looks like a designer made it. I don't "
                    "want to learn PowerPoint. I don't want to pick fonts."
                ),
                attribution="Every customer we talked to",
                role="Paraphrased, but only barely",
            ),
            ClosingSlide(
                headline="Ready to ship better decks?",
                cta="Start free at deckforge.app",
                contact="hello@deckforge.app",
            ),
        ],
    )


async def main() -> None:
    deck = build_full_deck()
    brand = BrandInputs(
        primary="1E2761",
        secondary="CADCFC",
        background="FFFFFF",
        personality="confident_corporate",
    )
    theme = Theme.from_brand(brand)

    out_dir = Path(__file__).parent.parent / "storage" / "smoke"
    out_dir.mkdir(parents=True, exist_ok=True)

    out = out_dir / "all_archetypes.pptx"
    Renderer(theme, watermark=False).render(deck, str(out))
    print(f"clean: {out}")

    out_wm = out_dir / "all_archetypes_watermarked.pptx"
    Renderer(theme, watermark=True).render(deck, str(out_wm))
    print(f"watermarked: {out_wm}")

    # Also exercise the deterministic generator end-to-end
    gen = DeterministicGenerator()
    parsed = await gen.generate(
        """# Sample brief

## Welcome to the demo
- This deck was parsed from markdown
- No AI involved

## What we'll cover

## The big idea
- Outline in, deck out
- It really is that simple

## Thanks
- hello@deckforge.app
""",
        deck_title="Outline parsing demo",
    )
    out_parsed = out_dir / "from_outline.pptx"
    Renderer(theme, watermark=True).render(parsed, str(out_parsed))
    print(f"parsed: {out_parsed}")
    print(f"  → {len(parsed.slides)} slides, kinds: {[s.kind for s in parsed.slides]}")


if __name__ == "__main__":
    asyncio.run(main())
