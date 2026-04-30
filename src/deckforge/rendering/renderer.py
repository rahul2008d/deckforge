"""Renderer — turns SlideIR + Theme into PPTX slides.

One Template per archetype. Renderer dispatches by `slide.kind`. All
coordinates in inches. Slide is 13.333 x 7.5 (16:9).

A `watermark` flag adds a bottom-corner mark to every slide. That's how the
free tier is gated: free users get watermarked decks, paid users don't.
The mark is a real shape so it can't be removed by deleting an image — only
by re-running export with paid credentials.
"""

from typing import Protocol

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

from ..slide_ir import (
    AgendaSlideModel,
    BulletsSlide,
    ClosingSlide,
    ComparisonSlide,
    Deck,
    ImageCaptionSlide,
    QuoteSlide,
    SectionDividerSlide,
    SingleStatSlide,
    Slide as SlideIR,
    TitleSlide,
)
from ..theme import Theme

from .templates_v2 import (
    TitleTemplate as TitleTemplateV2,
    BulletsTemplate as BulletsTemplateV2,
    SingleStatTemplate as SingleStatTemplateV2,
)
from .templates_v2_rest import (
    AgendaTemplate as AgendaTemplateV2,
    SectionDividerTemplate as SectionDividerTemplateV2,
    ComparisonTemplate as ComparisonTemplateV2,
    QuoteTemplate as QuoteTemplateV2,
    ImageCaptionTemplate as ImageCaptionTemplateV2,
    ClosingTemplate as ClosingTemplateV2,
    TimelineTemplate,
    MetricsGridTemplate,
)

SLIDE_W = 13.333
SLIDE_H = 7.5


# ---------------------------------------------------------------------------
# Drawing helpers
# ---------------------------------------------------------------------------


def _rgb(hex_str: str) -> RGBColor:
    return RGBColor.from_string(hex_str)


def _add_text(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    *,
    font: str,
    size: int,
    color: str,
    bold: bool = False,
    italic: bool = False,
    align: PP_ALIGN = PP_ALIGN.LEFT,
    anchor: MSO_ANCHOR = MSO_ANCHOR.TOP,
    line_spacing: float | None = None,
    tracking: int | None = None,
):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.margin_left = tf.margin_right = Emu(0)
    tf.margin_top = tf.margin_bottom = Emu(0)
    tf.word_wrap = True
    tf.vertical_anchor = anchor

    p = tf.paragraphs[0]
    p.alignment = align
    if line_spacing is not None:
        p.line_spacing = line_spacing

    run = p.add_run()
    run.text = text
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = _rgb(color)

    if tracking is not None:
        rPr = run._r.get_or_add_rPr()
        rPr.set("spc", str(tracking))

    return box


def _add_filled_rect(slide, x, y, w, h, fill_hex: str, *, line: str | None = None):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h)
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = _rgb(fill_hex)
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = _rgb(line)
    shape.shadow.inherit = False
    return shape


def _set_slide_background(slide, hex_color: str) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = _rgb(hex_color)


def _add_logo(slide, theme: Theme, *, x: float, y: float, height: float = 0.45):
    if not theme.logo_path:
        return None
    try:
        return slide.shapes.add_picture(
            theme.logo_path, Inches(x), Inches(y), height=Inches(height)
        )
    except (FileNotFoundError, OSError):
        return None


def _add_watermark(slide, theme: Theme) -> None:
    """Discreet bottom-right watermark for free-tier exports."""
    _add_text(
        slide,
        SLIDE_W - 2.4,
        SLIDE_H - 0.35,
        2.0,
        0.3,
        "Made with Deckforge",
        font=theme.type.body_family,
        size=9,
        color=theme.color.muted,
        align=PP_ALIGN.RIGHT,
        tracking=150,
    )


# ---------------------------------------------------------------------------
# Templates
# ---------------------------------------------------------------------------


class Template(Protocol):
    archetype: str
    def render(self, slide, ir, theme: Theme) -> None: ...


class TitleTemplate:
    archetype = "title"

    def render(self, slide, ir: TitleSlide, theme: Theme) -> None:
        c, t, s = theme.color, theme.type, theme.space
        _set_slide_background(slide, c.background)
        _add_logo(slide, theme, x=s.margin, y=s.margin, height=0.5)

        text_left = 1.0
        text_w = SLIDE_W - 2.0
        cursor_y = 2.6

        if ir.eyebrow:
            _add_text(
                slide, text_left, cursor_y - 0.55, text_w, 0.4,
                ir.eyebrow.upper(),
                font=t.head_family, size=t.eyebrow, color=c.primary,
                bold=True, align=PP_ALIGN.CENTER, tracking=300,
            )

        _add_text(
            slide, text_left, cursor_y, text_w, 1.6,
            ir.headline,
            font=t.head_family, size=t.h1, color=c.on_background,
            bold=True, align=PP_ALIGN.CENTER, line_spacing=1.05,
        )

        if ir.subtitle:
            _add_text(
                slide, text_left + 1.0, cursor_y + 1.7, text_w - 2.0, 1.0,
                ir.subtitle,
                font=t.body_family, size=t.h3, color=c.muted,
                align=PP_ALIGN.CENTER, line_spacing=1.3,
            )

        if ir.presenter:
            _add_text(
                slide, s.margin, SLIDE_H - s.margin - 0.4,
                SLIDE_W - 2 * s.margin, 0.4,
                ir.presenter,
                font=t.body_family, size=t.body_small, color=c.muted,
                align=PP_ALIGN.CENTER,
            )


class AgendaTemplate:
    archetype = "agenda"

    def render(self, slide, ir: AgendaSlideModel, theme: Theme) -> None:
        c, t, s = theme.color, theme.type, theme.space
        _set_slide_background(slide, c.background)
        _add_logo(slide, theme, x=s.margin, y=s.margin, height=0.45)

        _add_text(
            slide, s.margin, 1.0, SLIDE_W - 2 * s.margin, 0.9,
            ir.headline,
            font=t.head_family, size=t.h1, color=c.on_background,
            bold=True, line_spacing=1.05,
        )

        # Two-column list when 4+ items, single column otherwise
        items = ir.items
        n = len(items)
        list_top = 2.4
        list_h = 4.4

        if n <= 3:
            row_h = list_h / max(n, 1)
            for i, item in enumerate(items):
                self._render_row(
                    slide, theme,
                    x=s.margin + 0.2,
                    y=list_top + i * row_h,
                    w=SLIDE_W - 2 * s.margin - 0.4,
                    h=row_h,
                    n=i + 1,
                    title=item.title,
                    detail=item.detail,
                )
        else:
            col_w = (SLIDE_W - 2 * s.margin - 0.6) / 2
            row_h = list_h / 2  # always 2 rows; up to 4 items per row would be too dense
            # Row-major: even indices left, odd indices right, two rows
            for i, item in enumerate(items):
                col = i % 2
                row = i // 2
                self._render_row(
                    slide, theme,
                    x=s.margin + 0.2 + col * (col_w + 0.6),
                    y=list_top + row * row_h,
                    w=col_w,
                    h=row_h,
                    n=i + 1,
                    title=item.title,
                    detail=item.detail,
                )

    @staticmethod
    def _render_row(slide, theme: Theme, *, x, y, w, h, n: int, title: str, detail: str | None):
        c, t = theme.color, theme.type
        # Number circle
        circle = slide.shapes.add_shape(
            MSO_SHAPE.OVAL, Inches(x), Inches(y + 0.05), Inches(0.55), Inches(0.55)
        )
        circle.fill.solid()
        circle.fill.fore_color.rgb = _rgb(c.primary)
        circle.line.fill.background()
        circle.shadow.inherit = False
        # Number text
        _add_text(
            slide, x, y + 0.05, 0.55, 0.55,
            f"{n:02d}",
            font=t.head_family, size=14, color=c.on_primary,
            bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
        )
        # Title
        _add_text(
            slide, x + 0.8, y, w - 0.8, 0.5,
            title,
            font=t.head_family, size=t.h3, color=c.on_background,
            bold=True, line_spacing=1.15,
        )
        if detail:
            _add_text(
                slide, x + 0.8, y + 0.55, w - 0.8, h - 0.55,
                detail,
                font=t.body_family, size=t.body_small, color=c.muted,
                line_spacing=1.35,
            )


class SectionDividerTemplate:
    archetype = "section"

    def render(self, slide, ir: SectionDividerSlide, theme: Theme) -> None:
        c, t, s = theme.color, theme.type, theme.space
        _set_slide_background(slide, c.primary)

        # Big number, oversize
        _add_text(
            slide, s.margin, 1.5, 6.0, 4.0,
            ir.number,
            font=t.head_family, size=200, color=c.on_primary,
            bold=True, line_spacing=1.0, tracking=-100,
        )

        # Title to the right of the number
        _add_text(
            slide, 6.5, 2.6, SLIDE_W - 6.5 - s.margin, 1.4,
            ir.title,
            font=t.head_family, size=t.h1, color=c.on_primary,
            bold=True, line_spacing=1.05,
        )

        if ir.blurb:
            _add_text(
                slide, 6.5, 4.3, SLIDE_W - 6.5 - s.margin, 2.0,
                ir.blurb,
                font=t.body_family, size=t.body, color=c.on_primary,
                line_spacing=1.45,
            )


class BulletsTemplate:
    archetype = "bullets"

    def render(self, slide, ir: BulletsSlide, theme: Theme) -> None:
        c, t, s = theme.color, theme.type, theme.space
        _set_slide_background(slide, c.background)
        _add_logo(slide, theme, x=s.margin, y=s.margin, height=0.45)

        _add_text(
            slide, s.margin, 1.0, SLIDE_W - 2 * s.margin, 1.4,
            ir.headline,
            font=t.head_family, size=t.h2, color=c.on_background,
            bold=True, line_spacing=1.1,
        )

        # Bullets in a single textbox
        list_top = 2.6
        list_h = 4.0
        box = slide.shapes.add_textbox(
            Inches(s.margin + 0.2),
            Inches(list_top),
            Inches(SLIDE_W - 2 * s.margin - 0.4),
            Inches(list_h),
        )
        tf = box.text_frame
        tf.margin_left = tf.margin_right = Emu(0)
        tf.margin_top = tf.margin_bottom = Emu(0)
        tf.word_wrap = True

        for i, point in enumerate(ir.bullets):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = PP_ALIGN.LEFT
            p.line_spacing = 1.4
            p.space_after = Pt(10)

            bullet = p.add_run()
            bullet.text = "—  "
            bullet.font.name = t.body_family
            bullet.font.size = Pt(t.body)
            bullet.font.color.rgb = _rgb(c.primary)
            bullet.font.bold = True

            text = p.add_run()
            text.text = point
            text.font.name = t.body_family
            text.font.size = Pt(t.body)
            text.font.color.rgb = _rgb(c.on_background)

        if ir.supporting:
            _add_text(
                slide, s.margin, SLIDE_H - s.margin - 0.5,
                SLIDE_W - 2 * s.margin, 0.4,
                ir.supporting,
                font=t.body_family, size=t.body_small, color=c.muted,
                italic=True,
            )


class SingleStatTemplate:
    archetype = "single_stat"

    def render(self, slide, ir: SingleStatSlide, theme: Theme) -> None:
        c, t, s = theme.color, theme.type, theme.space
        _set_slide_background(slide, c.background)
        _add_logo(slide, theme, x=s.margin, y=s.margin, height=0.45)

        gutter = s.gutter
        left_x = s.margin + 0.4
        left_w = (SLIDE_W - 2 * s.margin - 0.8) * 0.58
        right_x = left_x + left_w + gutter
        right_w = SLIDE_W - s.margin - right_x

        _add_text(
            slide, left_x, 2.2, left_w, 2.4,
            ir.value,
            font=t.head_family, size=t.display, color=c.primary,
            bold=True, line_spacing=1.0, tracking=-50,
        )

        _add_text(
            slide, left_x, 4.7, left_w, 0.6,
            ir.label,
            font=t.head_family, size=t.h3, color=c.on_background,
            bold=True,
        )

        if ir.supporting:
            _add_text(
                slide, right_x, 2.6, right_w, 3.0,
                ir.supporting,
                font=t.body_family, size=t.body, color=c.on_background,
                line_spacing=1.45,
            )

        if ir.attribution:
            _add_text(
                slide, s.margin, SLIDE_H - s.margin - 0.35,
                SLIDE_W - 2 * s.margin, 0.3,
                f"Source: {ir.attribution.text}",
                font=t.body_family, size=t.caption, color=c.muted,
                italic=True,
            )


class ComparisonTemplate:
    archetype = "comparison"

    def render(self, slide, ir: ComparisonSlide, theme: Theme) -> None:
        c, t, s = theme.color, theme.type, theme.space
        _set_slide_background(slide, c.background)
        _add_logo(slide, theme, x=s.margin, y=s.margin, height=0.45)

        _add_text(
            slide, s.margin, 0.55, SLIDE_W - 2 * s.margin, 1.6,
            ir.headline,
            font=t.head_family, size=t.h2, color=c.on_background,
            bold=True, line_spacing=1.1,
        )

        col_top = 2.35
        col_h = 4.0
        gutter = 0.5
        col_w = (SLIDE_W - 2 * s.margin - gutter) / 2
        left_x = s.margin
        right_x = left_x + col_w + gutter

        for item, x in [(ir.left, left_x), (ir.right, right_x)]:
            card_fill = c.accent_soft if item.accent else c.surface
            border = c.primary if item.accent else None
            card = _add_filled_rect(slide, x, col_top, col_w, col_h, card_fill, line=border)
            if item.accent:
                card.line.width = Pt(2)

            _add_text(
                slide, x + 0.4, col_top + 0.35, col_w - 0.8, 0.7,
                item.title,
                font=t.head_family, size=t.h3, color=c.on_background,
                bold=True,
            )

            box = slide.shapes.add_textbox(
                Inches(x + 0.4), Inches(col_top + 1.1),
                Inches(col_w - 0.8), Inches(col_h - 1.4),
            )
            tf = box.text_frame
            tf.margin_left = tf.margin_right = Emu(0)
            tf.margin_top = tf.margin_bottom = Emu(0)
            tf.word_wrap = True

            for i, point in enumerate(item.points):
                p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
                p.alignment = PP_ALIGN.LEFT
                p.line_spacing = 1.35
                p.space_after = Pt(8)
                bullet = p.add_run()
                bullet.text = "•  "
                bullet.font.name = t.body_family
                bullet.font.size = Pt(t.body)
                bullet.font.color.rgb = _rgb(c.primary)
                bullet.font.bold = True
                text = p.add_run()
                text.text = point
                text.font.name = t.body_family
                text.font.size = Pt(t.body)
                text.font.color.rgb = _rgb(c.on_background)

        if ir.takeaway:
            _add_text(
                slide, s.margin, col_top + col_h + 0.25,
                SLIDE_W - 2 * s.margin, 0.4,
                ir.takeaway,
                font=t.body_family, size=t.body_small, color=c.muted,
                italic=True,
            )


class QuoteTemplate:
    archetype = "quote"

    def render(self, slide, ir: QuoteSlide, theme: Theme) -> None:
        c, t, s = theme.color, theme.type, theme.space
        _set_slide_background(slide, c.background)
        _add_logo(slide, theme, x=s.margin, y=s.margin, height=0.45)

        # Big curly quote mark in primary
        _add_text(
            slide, s.margin + 0.5, 1.4, 1.5, 1.5,
            "\u201C",
            font=t.head_family, size=180, color=c.primary,
            bold=True, line_spacing=1.0,
        )

        # Quote body
        _add_text(
            slide, 2.4, 2.0, SLIDE_W - 2.4 - s.margin, 3.4,
            ir.quote,
            font=t.head_family, size=t.h2, color=c.on_background,
            line_spacing=1.3,
        )

        # Attribution
        _add_text(
            slide, 2.4, SLIDE_H - 1.6, SLIDE_W - 2.4 - s.margin, 0.5,
            f"— {ir.attribution}",
            font=t.body_family, size=t.body, color=c.on_background,
            bold=True,
        )
        if ir.role:
            _add_text(
                slide, 2.4, SLIDE_H - 1.1, SLIDE_W - 2.4 - s.margin, 0.4,
                ir.role,
                font=t.body_family, size=t.body_small, color=c.muted,
                italic=True,
            )


class ImageCaptionTemplate:
    archetype = "image_caption"

    def render(self, slide, ir: ImageCaptionSlide, theme: Theme) -> None:
        c, t, s = theme.color, theme.type, theme.space
        _set_slide_background(slide, c.background)
        _add_logo(slide, theme, x=s.margin, y=s.margin, height=0.45)

        # Half-bleed image
        img_w = SLIDE_W * 0.5
        img_x = SLIDE_W - img_w if ir.image_side == "right" else 0.0
        try:
            slide.shapes.add_picture(
                ir.image.path, Inches(img_x), Inches(0), width=Inches(img_w), height=Inches(SLIDE_H)
            )
        except (FileNotFoundError, OSError):
            # Fall back to a colored block so the slide still renders
            _add_filled_rect(slide, img_x, 0, img_w, SLIDE_H, c.accent_soft)

        # Text on the other side
        text_x = 0.0 if ir.image_side == "right" else img_w
        text_pad = s.margin + 0.4
        text_left = text_x + text_pad
        text_w = img_w - 2 * text_pad

        _add_text(
            slide, text_left, 2.4, text_w, 1.6,
            ir.headline,
            font=t.head_family, size=t.h2, color=c.on_background,
            bold=True, line_spacing=1.1,
        )
        _add_text(
            slide, text_left, 4.2, text_w, 2.4,
            ir.body,
            font=t.body_family, size=t.body, color=c.on_background,
            line_spacing=1.5,
        )


class ClosingTemplate:
    archetype = "closing"

    def render(self, slide, ir: ClosingSlide, theme: Theme) -> None:
        c, t = theme.color, theme.type
        _set_slide_background(slide, c.primary)

        _add_text(
            slide, 1.0, 2.7, SLIDE_W - 2.0, 1.4,
            ir.headline,
            font=t.head_family, size=t.h1, color=c.on_primary,
            bold=True, align=PP_ALIGN.CENTER, line_spacing=1.05,
        )

        if ir.cta:
            _add_text(
                slide, 1.0, 4.2, SLIDE_W - 2.0, 0.6,
                ir.cta,
                font=t.body_family, size=t.h3, color=c.on_primary,
                align=PP_ALIGN.CENTER, line_spacing=1.3,
            )

        if ir.contact:
            _add_text(
                slide, 1.0, SLIDE_H - 1.2, SLIDE_W - 2.0, 0.5,
                ir.contact,
                font=t.body_family, size=t.body, color=c.on_primary,
                align=PP_ALIGN.CENTER, tracking=200,
            )


# ---------------------------------------------------------------------------
# Renderer
# ---------------------------------------------------------------------------


TEMPLATES: dict[str, Template] = {
    "title": TitleTemplateV2(),
    "agenda": AgendaTemplateV2(),
    "section": SectionDividerTemplateV2(),
    "bullets": BulletsTemplateV2(),
    "single_stat": SingleStatTemplateV2(),
    "comparison": ComparisonTemplateV2(),
    "quote": QuoteTemplateV2(),
    "image_caption": ImageCaptionTemplateV2(),
    "closing": ClosingTemplateV2(),
    "timeline": TimelineTemplate(),
    "metrics_grid": MetricsGridTemplate(),
}


class Renderer:
    """Renders Deck → .pptx file at output_path. Returns the path written."""

    def __init__(self, theme: Theme, *, watermark: bool = False):
        self.theme = theme
        self.watermark = watermark

    def render(self, deck: Deck, output_path: str) -> str:
        prs = Presentation()
        prs.slide_width = Inches(SLIDE_W)
        prs.slide_height = Inches(SLIDE_H)
        blank_layout = prs.slide_layouts[6]

        for ir in deck.slides:
            template = TEMPLATES.get(ir.kind)
            if template is None:
                raise ValueError(f"No template for slide kind: {ir.kind}")
            slide = prs.slides.add_slide(blank_layout)
            template.render(slide, ir, self.theme)
            if self.watermark:
                _add_watermark(slide, self.theme)

        prs.save(output_path)
        return output_path
