"""Sandbox-only smoke render — uses dataclass shims because pydantic isn't
installable in this offline environment. The production code uses Pydantic
(see src/deckforge/slide_ir.py); this file just proves the renderer geometry
works against equivalent shapes.

Run: python3 tests/sandbox_smoke.py
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

# Make the renderer importable
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))


# ---------------------------------------------------------------------------
# Dataclass shims that quack like the Pydantic models
# ---------------------------------------------------------------------------


@dataclass
class Attribution:
    text: str
    url: str | None = None


@dataclass
class ImageRef:
    path: str
    alt: str = ""


@dataclass
class TitleSlide:
    headline: str
    subtitle: str | None = None
    eyebrow: str | None = None
    presenter: str | None = None
    kind: Literal["title"] = "title"


@dataclass
class AgendaItem:
    title: str
    detail: str | None = None


@dataclass
class AgendaSlideModel:
    headline: str
    items: list[AgendaItem]
    kind: Literal["agenda"] = "agenda"


@dataclass
class SectionDividerSlide:
    number: str
    title: str
    blurb: str | None = None
    kind: Literal["section"] = "section"


@dataclass
class BulletsSlide:
    headline: str
    bullets: list[str]
    supporting: str | None = None
    kind: Literal["bullets"] = "bullets"


@dataclass
class SingleStatSlide:
    value: str
    label: str
    supporting: str | None = None
    attribution: Attribution | None = None
    kind: Literal["single_stat"] = "single_stat"


@dataclass
class ComparisonItem:
    title: str
    points: list[str]
    accent: bool = False


@dataclass
class ComparisonSlide:
    headline: str
    left: ComparisonItem
    right: ComparisonItem
    takeaway: str | None = None
    kind: Literal["comparison"] = "comparison"


@dataclass
class QuoteSlide:
    quote: str
    attribution: str
    role: str | None = None
    kind: Literal["quote"] = "quote"


@dataclass
class ImageCaptionSlide:
    image: ImageRef
    headline: str
    body: str
    image_side: Literal["left", "right"] = "right"
    kind: Literal["image_caption"] = "image_caption"


@dataclass
class ClosingSlide:
    headline: str = "Thank you"
    cta: str | None = None
    contact: str | None = None
    kind: Literal["closing"] = "closing"


@dataclass
class DeckMeta:
    title: str
    author: str | None = None
    purpose: str = "general"


@dataclass
class Deck:
    meta: DeckMeta
    slides: list[Any] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Theme — copy of theme.py logic without pydantic
# ---------------------------------------------------------------------------


def _hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _rgb_to_hex(r, g, b) -> str:
    return f"{r:02X}{g:02X}{b:02X}"


def _relative_luminance(hex_color: str) -> float:
    r, g, b = _hex_to_rgb(hex_color)
    def lin(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def _contrast(a, b):
    la, lb = _relative_luminance(a), _relative_luminance(b)
    lighter, darker = max(la, lb), min(la, lb)
    return (lighter + 0.05) / (darker + 0.05)


def _mix(a, b, t):
    ra, ga, ba = _hex_to_rgb(a)
    rb, gb, bb = _hex_to_rgb(b)
    return _rgb_to_hex(round(ra + (rb - ra) * t), round(ga + (gb - ga) * t), round(ba + (bb - ba) * t))


def _on(bg):
    return "1A1A1A" if _contrast(bg, "1A1A1A") >= _contrast(bg, "FAFAFA") else "FAFAFA"


@dataclass
class ColorTokens:
    primary: str; secondary: str; background: str; surface: str
    on_background: str; on_primary: str; on_secondary: str
    muted: str; rule: str; accent_soft: str


@dataclass
class TypeTokens:
    head_family: str = "Calibri"; body_family: str = "Calibri"
    eyebrow: int = 11; body: int = 16; body_small: int = 13; caption: int = 10
    h1: int = 44; h2: int = 32; h3: int = 22; display: int = 120


@dataclass
class SpaceTokens:
    margin: float = 0.6; gutter: float = 0.4; block_gap: float = 0.35; tight_gap: float = 0.15


@dataclass
class MotionTokens:
    intensity: str; section_transition: str; content_transition: str


@dataclass
class Theme:
    color: ColorTokens
    type: TypeTokens
    space: SpaceTokens
    motion: MotionTokens
    logo_path: str | None = None
    personality: str = "confident_corporate"


def make_theme(primary, secondary, background="FFFFFF", head="Georgia", body="Calibri") -> Theme:
    bg = background.lstrip("#"); pr = primary.lstrip("#"); sc = secondary.lstrip("#")
    on_bg = _on(bg)
    if _relative_luminance(bg) > 0.5:
        surface = _mix(bg, pr, 0.04); muted = _mix(on_bg, bg, 0.45)
        rule = _mix(on_bg, bg, 0.85); accent_soft = _mix(bg, pr, 0.10)
    else:
        surface = _mix(bg, "FFFFFF", 0.06); muted = _mix(on_bg, bg, 0.35)
        rule = _mix(on_bg, bg, 0.75); accent_soft = _mix(bg, pr, 0.20)
    color = ColorTokens(pr, sc, bg, surface, on_bg, _on(pr), _on(sc), muted, rule, accent_soft)
    return Theme(
        color=color,
        type=TypeTokens(head_family=head, body_family=body),
        space=SpaceTokens(),
        motion=MotionTokens("standard", "morph", "fade"),
    )


# ---------------------------------------------------------------------------
# Patch the renderer to import from this module instead of pydantic models
# ---------------------------------------------------------------------------

# We can't patch the renderer's imports without pydantic being available, so
# we'll inline the renderer's drawing functions and call the templates by
# their `render(slide, ir, theme)` interface — they only access attribute
# access on `ir`, which works identically with dataclasses.

# Stub out pydantic so renderer.py can import the slide_ir module's *names*.
# We replace the slide_ir module before renderer.py imports it.
import types as _types

slide_ir_stub = _types.ModuleType("deckforge.slide_ir")
slide_ir_stub.TitleSlide = TitleSlide
slide_ir_stub.AgendaSlideModel = AgendaSlideModel
slide_ir_stub.SectionDividerSlide = SectionDividerSlide
slide_ir_stub.BulletsSlide = BulletsSlide
slide_ir_stub.SingleStatSlide = SingleStatSlide
slide_ir_stub.ComparisonSlide = ComparisonSlide
slide_ir_stub.QuoteSlide = QuoteSlide
slide_ir_stub.ImageCaptionSlide = ImageCaptionSlide
slide_ir_stub.ClosingSlide = ClosingSlide
slide_ir_stub.Deck = Deck
slide_ir_stub.Slide = object  # type alias placeholder
sys.modules["deckforge.slide_ir"] = slide_ir_stub

theme_stub = _types.ModuleType("deckforge.theme")
theme_stub.Theme = Theme
theme_stub.BrandInputs = object
sys.modules["deckforge.theme"] = theme_stub

# Now import the renderer's drawing module
import importlib.util

# Stub the rendering package itself so the relative imports in renderer.py resolve
rendering_pkg = _types.ModuleType("deckforge.rendering")
rendering_pkg.__path__ = [str(Path(__file__).parent.parent / "src" / "deckforge" / "rendering")]
sys.modules["deckforge.rendering"] = rendering_pkg

# Stub the deckforge package
deckforge_pkg = _types.ModuleType("deckforge")
deckforge_pkg.__path__ = [str(Path(__file__).parent.parent / "src" / "deckforge")]
sys.modules["deckforge"] = deckforge_pkg

spec = importlib.util.spec_from_file_location(
    "deckforge.rendering.renderer",
    Path(__file__).parent.parent / "src" / "deckforge" / "rendering" / "renderer.py",
)
renderer_module = importlib.util.module_from_spec(spec)
sys.modules["deckforge.rendering.renderer"] = renderer_module
spec.loader.exec_module(renderer_module)

Renderer = renderer_module.Renderer


# ---------------------------------------------------------------------------
# Build & render
# ---------------------------------------------------------------------------


def main():
    deck = Deck(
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
    theme = make_theme("1E2761", "CADCFC")

    out_dir = Path("/home/claude/deckforge/storage/smoke")
    out_dir.mkdir(parents=True, exist_ok=True)

    Renderer(theme, watermark=True).render(deck, str(out_dir / "all_archetypes_watermarked.pptx"))
    Renderer(theme, watermark=False).render(deck, str(out_dir / "all_archetypes.pptx"))
    print("rendered:", out_dir)


if __name__ == "__main__":
    main()
