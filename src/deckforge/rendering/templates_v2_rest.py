"""v2 templates — remaining 6 archetype upgrades + 2 new archetypes.

  - AgendaTemplate: numbered cards in row-major grid, alternating accents
  - SectionDividerTemplate: oversized number on gradient + progress dots
  - ComparisonTemplate: VS-style header, accented winner card with check icon
  - QuoteTemplate: oversized brand-colored quote mark, asymmetric balance
  - ImageCaptionTemplate: half-bleed accent block (since we have no images)
  - ClosingTemplate: mirrors title with reversed gradient
  - TimelineTemplate: NEW — horizontal milestone strip with connected dots
  - MetricsGridTemplate: NEW — 3 or 4 stat dashboard
"""

from __future__ import annotations

from typing import Any

from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

from ..assets import pick_icon
from ..slide_ir import (
    AgendaSlideModel,
    ClosingSlide,
    ComparisonSlide,
    ImageCaptionSlide,
    QuoteSlide,
    SectionDividerSlide,
)
from ..theme import Theme
from .primitives import (
    add_card,
    add_circle,
    add_corner_block,
    add_gradient_rect,
    add_half_bleed,
    add_icon,
    add_icon_circle,
    add_logo,
    add_pill,
    add_rect,
    add_text,
    set_slide_background,
    _rgb,
)

SLIDE_W = 13.333
SLIDE_H = 7.5


# ---------------------------------------------------------------------------
# Agenda — numbered cards in a 2x2 or 2x3 grid
# ---------------------------------------------------------------------------


class AgendaTemplate:
    archetype = "agenda"

    def render(self, slide: Any, ir: AgendaSlideModel, theme: Theme) -> None:
        c, t, s = theme.color, theme.type, theme.space
        set_slide_background(slide, c.background)

        # Accent strip down the left edge
        add_rect(slide, 0, 0, 0.18, SLIDE_H, fill=c.primary)

        # Eyebrow pill
        add_pill(
            slide, s.margin + 0.2, s.margin, "AGENDA",
            bg_color=c.accent_soft,
            text_color=c.primary,
            font=t.head_family,
            size=t.eyebrow,
        )

        # Headline
        add_text(
            slide, s.margin + 0.2, 1.3, SLIDE_W - 2 * s.margin - 0.2, 1.2,
            ir.headline,
            font=t.head_family, size=t.h1, color=c.on_background,
            bold=True, line_spacing=1.05, tracking=-15,
        )

        # Items in 2-column row-major grid
        items = ir.items
        n = len(items)
        list_top = 2.9
        list_h = 4.0
        margin_x = s.margin + 0.2
        gutter = 0.4
        col_w = (SLIDE_W - 2 * margin_x - gutter) / 2

        # Determine row count: 2 items = 1 row, 3-4 = 2 rows, 5-7 = 3-4 rows
        if n <= 2:
            rows = 1
        elif n <= 4:
            rows = 2
        else:
            rows = (n + 1) // 2

        row_h = list_h / rows
        for i, item in enumerate(items):
            col = i % 2
            row = i // 2
            x = margin_x + col * (col_w + gutter)
            y = list_top + row * row_h

            # Number circle
            add_circle(slide, x, y + 0.05, 0.7, fill=c.primary)
            add_text(
                slide, x, y + 0.05, 0.7, 0.7, f"{i + 1:02d}",
                font=t.head_family, size=18, color=c.on_primary,
                bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
                tracking=-30,
            )

            # Title
            add_text(
                slide, x + 0.95, y, col_w - 1.0, 0.55,
                item.title,
                font=t.head_family, size=t.h3, color=c.on_background,
                bold=True, line_spacing=1.15,
            )

            # Detail
            if item.detail:
                add_text(
                    slide, x + 0.95, y + 0.6, col_w - 1.0, row_h - 0.7,
                    item.detail,
                    font=t.body_family, size=t.body_small, color=c.muted,
                    line_spacing=1.4,
                )

        add_logo(slide, theme.logo_path, position="top-right", size=0.5)


# ---------------------------------------------------------------------------
# Section divider — gradient bg, oversized number, deck progress dots
# ---------------------------------------------------------------------------


class SectionDividerTemplate:
    archetype = "section"

    def render(self, slide: Any, ir: SectionDividerSlide, theme: Theme) -> None:
        c, t, s = theme.color, theme.type, theme.space

        # Full-slide gradient — the most cinematic moment in the deck
        set_slide_background(slide, c.primary)
        add_gradient_rect(
            slide, 0, 0, SLIDE_W, SLIDE_H,
            color_a=c.primary, color_b=c.secondary, angle=135,
        )

        # SECTION pill at top
        add_pill(
            slide, s.margin, s.margin, "SECTION",
            bg_color=c.background,
            text_color=c.primary,
            font=t.head_family,
            size=t.eyebrow,
        )

        # Massive number — left side, oversized
        add_text(
            slide, s.margin, 1.3, 6.5, 5.0,
            ir.number,
            font=t.head_family, size=280, color=c.on_primary,
            bold=True, line_spacing=1.0, tracking=-200,
        )

        # Title to the right of the number
        add_text(
            slide, 7.0, 2.4, SLIDE_W - 7.0 - s.margin, 1.6,
            ir.title,
            font=t.head_family, size=t.h1, color=c.on_primary,
            bold=True, line_spacing=1.05, tracking=-20,
        )

        if ir.blurb:
            add_text(
                slide, 7.0, 4.2, SLIDE_W - 7.0 - s.margin, 2.4,
                ir.blurb,
                font=t.body_family, size=t.body, color=c.on_primary,
                line_spacing=1.5,
            )


# ---------------------------------------------------------------------------
# Comparison — VS header, side-by-side cards with icons
# ---------------------------------------------------------------------------


class ComparisonTemplate:
    archetype = "comparison"

    def render(self, slide: Any, ir: ComparisonSlide, theme: Theme) -> None:
        c, t, s = theme.color, theme.type, theme.space
        set_slide_background(slide, c.background)

        # Accent strip
        add_rect(slide, 0, 0, 0.18, SLIDE_H, fill=c.primary)

        # Headline
        add_text(
            slide, s.margin + 0.2, 0.6, SLIDE_W - 2 * s.margin - 0.2, 1.6,
            ir.headline,
            font=t.head_family, size=t.h2, color=c.on_background,
            bold=True, line_spacing=1.1, tracking=-15,
        )

        # Two cards
        col_top = 2.45
        col_h = 4.1
        gutter = 0.5
        margin_x = s.margin + 0.2
        col_w = (SLIDE_W - 2 * margin_x - gutter) / 2
        left_x = margin_x
        right_x = left_x + col_w + gutter

        # Render left card (default style)
        self._render_card(slide, theme, ir.left, x=left_x, y=col_top, w=col_w, h=col_h)
        # Render right card
        self._render_card(slide, theme, ir.right, x=right_x, y=col_top, w=col_w, h=col_h)

        # VS circle in center, overlaying the gutter
        vs_diameter = 0.85
        vs_cx = (left_x + col_w + right_x) / 2
        vs_cy = col_top + col_h / 2 - 1.0
        add_circle(
            slide,
            vs_cx - vs_diameter / 2, vs_cy - vs_diameter / 2,
            vs_diameter, fill=c.primary,
        )
        add_text(
            slide, vs_cx - vs_diameter / 2, vs_cy - vs_diameter / 2,
            vs_diameter, vs_diameter, "VS",
            font=t.head_family, size=18, color=c.on_primary,
            bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
            tracking=200,
        )

        # Takeaway strap
        if ir.takeaway:
            add_text(
                slide, s.margin + 0.2, SLIDE_H - s.margin - 0.4,
                SLIDE_W - 2 * s.margin - 0.2, 0.4,
                ir.takeaway,
                font=t.body_family, size=t.body_small, color=c.muted,
                italic=True,
            )

        add_logo(slide, theme.logo_path, position="top-right", size=0.5)

    def _render_card(self, slide, theme: Theme, item, *, x, y, w, h) -> None:
        c, t = theme.color, theme.type

        # Card with accent (winner) gets primary fill; loser gets surface
        if item.accent:
            card_fill = c.primary
            text_color = c.on_primary
            point_color = c.on_primary
            bullet_color = c.background
            title_color = c.on_primary
        else:
            card_fill = c.surface
            text_color = c.on_background
            point_color = c.on_background
            bullet_color = c.muted
            title_color = c.on_background

        add_card(
            slide, x, y, w, h,
            fill=card_fill,
            accent_color=None,
        )

        # Card title
        add_text(
            slide, x + 0.45, y + 0.4, w - 0.9, 0.65,
            item.title,
            font=t.head_family, size=t.h3, color=title_color,
            bold=True, line_spacing=1.15, tracking=-10,
        )

        # Bullets — clean, no card-within-card
        from pptx.util import Inches as _In, Emu as _Emu, Pt as _Pt

        box = slide.shapes.add_textbox(
            _In(x + 0.45), _In(y + 1.25),
            _In(w - 0.9), _In(h - 1.5),
        )
        tf = box.text_frame
        tf.margin_left = tf.margin_right = _Emu(0)
        tf.margin_top = tf.margin_bottom = _Emu(0)
        tf.word_wrap = True

        for i, point in enumerate(item.points):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = PP_ALIGN.LEFT
            p.line_spacing = 1.4
            p.space_after = _Pt(8)

            # Use check for winner, dot for loser
            glyph = "✓  " if item.accent else "·  "
            bullet = p.add_run()
            bullet.text = glyph
            bullet.font.name = t.body_family
            bullet.font.size = _Pt(t.body)
            bullet.font.color.rgb = _rgb(bullet_color)
            bullet.font.bold = True

            text = p.add_run()
            text.text = point
            text.font.name = t.body_family
            text.font.size = _Pt(t.body)
            text.font.color.rgb = _rgb(point_color)


# ---------------------------------------------------------------------------
# Quote — oversized brand-colored quote mark, big serif text
# ---------------------------------------------------------------------------


class QuoteTemplate:
    archetype = "quote"

    def render(self, slide: Any, ir: QuoteSlide, theme: Theme) -> None:
        c, t, s = theme.color, theme.type, theme.space
        set_slide_background(slide, c.background)

        # Half-bleed gradient on right (subtle)
        bleed_w = 4.5
        add_gradient_rect(
            slide, SLIDE_W - bleed_w, 0, bleed_w, SLIDE_H,
            color_a=c.primary, color_b=c.secondary, angle=135,
        )

        # Massive curly quote mark — left side, primary color
        add_text(
            slide, 0.5, 0.5, 3.0, 3.0,
            "\u201C",
            font=t.head_family, size=280, color=c.primary,
            bold=True, line_spacing=1.0,
        )

        # Quote text — left of the bleed
        text_w = SLIDE_W - bleed_w - 1.0 - 0.5
        add_text(
            slide, 1.5, 2.2, text_w, 3.5,
            ir.quote,
            font=t.head_family, size=t.h2, color=c.on_background,
            line_spacing=1.3,
        )

        # Attribution block — left side bottom
        attr_y = SLIDE_H - 1.5
        # Small accent dash
        add_rect(slide, 1.5, attr_y, 0.4, 0.04, fill=c.primary)
        add_text(
            slide, 1.5, attr_y + 0.12, text_w, 0.45,
            ir.attribution,
            font=t.body_family, size=t.body, color=c.on_background,
            bold=True, tracking=-5,
        )
        if ir.role:
            add_text(
                slide, 1.5, attr_y + 0.6, text_w, 0.4,
                ir.role,
                font=t.body_family, size=t.body_small, color=c.muted,
                italic=True,
            )

        # Decorative dots in the bleed
        add_circle(slide, SLIDE_W - 1.4, 1.0, 0.55, fill=c.background)
        add_circle(slide, SLIDE_W - 1.2, 1.2, 0.18, fill=c.primary)

        add_logo(slide, theme.logo_path, position="top-right", size=0.5)


# ---------------------------------------------------------------------------
# ImageCaption — fallback when image is missing: half-bleed gradient + icon
# ---------------------------------------------------------------------------


class ImageCaptionTemplate:
    archetype = "image_caption"

    def render(self, slide: Any, ir: ImageCaptionSlide, theme: Theme) -> None:
        c, t, s = theme.color, theme.type, theme.space
        set_slide_background(slide, c.background)

        bleed_w = SLIDE_W * 0.5
        bleed_x = SLIDE_W - bleed_w if ir.image_side == "right" else 0.0
        text_x = 0.0 if ir.image_side == "right" else bleed_w

        # Try the image first; fall back to a designed gradient block
        rendered_image = False
        try:
            slide.shapes.add_picture(
                ir.image.path, Inches(bleed_x), Inches(0),
                width=Inches(bleed_w), height=Inches(SLIDE_H),
            )
            rendered_image = True
        except (FileNotFoundError, OSError):
            # Designed fallback: gradient + big icon
            add_gradient_rect(
                slide, bleed_x, 0, bleed_w, SLIDE_H,
                color_a=c.primary, color_b=c.secondary, angle=135,
            )
            # Large concentric circles for visual interest
            cx = bleed_x + bleed_w / 2
            cy = SLIDE_H / 2
            add_circle(slide, cx - 1.8, cy - 1.8, 3.6, fill=c.background)
            # Icon based on the headline
            icon_name = pick_icon(ir.headline)
            add_icon(
                slide, cx - 0.8, cy - 0.8,
                name=icon_name, color=c.primary, size=1.6,
            )

        # Text on opposite side
        text_pad = s.margin + 0.4
        text_left = text_x + text_pad
        text_w = bleed_w - 2 * text_pad

        # Small eyebrow
        eyebrow = "DETAIL"
        add_pill(
            slide, text_left, 1.5, eyebrow,
            bg_color=c.accent_soft,
            text_color=c.primary,
            font=t.head_family,
            size=t.eyebrow,
        )

        add_text(
            slide, text_left, 2.2, text_w, 1.8,
            ir.headline,
            font=t.head_family, size=t.h2, color=c.on_background,
            bold=True, line_spacing=1.1, tracking=-15,
        )
        add_text(
            slide, text_left, 4.3, text_w, 2.6,
            ir.body,
            font=t.body_family, size=t.body, color=c.on_background,
            line_spacing=1.5,
        )

        add_logo(slide, theme.logo_path, position="top-right", size=0.5)


# ---------------------------------------------------------------------------
# Closing — mirrors title with reversed gradient
# ---------------------------------------------------------------------------


class ClosingTemplate:
    archetype = "closing"

    def render(self, slide: Any, ir: ClosingSlide, theme: Theme) -> None:
        c, t, s = theme.color, theme.type, theme.space

        # Full gradient bg
        set_slide_background(slide, c.primary)
        add_gradient_rect(
            slide, 0, 0, SLIDE_W, SLIDE_H,
            color_a=c.secondary, color_b=c.primary, angle=135,
        )

        # Decorative shapes
        add_circle(slide, SLIDE_W - 2.0, 0.8, 0.9, fill=c.background)
        add_circle(slide, SLIDE_W - 1.6, 1.2, 0.3, fill=c.primary)
        add_circle(slide, 0.6, SLIDE_H - 1.6, 0.6, fill=c.background)

        # Headline — center
        add_text(
            slide, 1.0, 2.5, SLIDE_W - 2.0, 1.8,
            ir.headline,
            font=t.head_family, size=t.h1 + 8, color=c.on_primary,
            bold=True, align=PP_ALIGN.CENTER, line_spacing=1.05, tracking=-25,
        )

        if ir.cta:
            add_text(
                slide, 1.0, 4.5, SLIDE_W - 2.0, 0.8,
                ir.cta,
                font=t.body_family, size=t.h3, color=c.on_primary,
                align=PP_ALIGN.CENTER, line_spacing=1.3,
            )

        if ir.contact:
            # Contact in a pill at the bottom — width sized for the email
            contact_w = max(2.6, len(ir.contact) * 0.13 + 0.6)
            contact_x = SLIDE_W / 2 - contact_w / 2
            from pptx.enum.shapes import MSO_SHAPE
            pill = slide.shapes.add_shape(
                MSO_SHAPE.ROUNDED_RECTANGLE,
                Inches(contact_x), Inches(SLIDE_H - 1.0),
                Inches(contact_w), Inches(0.55),
            )
            pill.fill.solid()
            pill.fill.fore_color.rgb = _rgb(c.background)
            pill.line.fill.background()
            pill.shadow.inherit = False
            pill.adjustments[0] = 0.5
            add_text(
                slide, contact_x, SLIDE_H - 1.0, contact_w, 0.55,
                ir.contact,
                font=t.body_family, size=t.body, color=c.primary,
                bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
                tracking=100,
            )

        add_logo(slide, theme.logo_path, position="top-right", size=0.5)


# ---------------------------------------------------------------------------
# Timeline — NEW archetype: horizontal milestone strip
# ---------------------------------------------------------------------------


class TimelineTemplate:
    """Horizontal timeline with up to 5 milestones connected by a line.

    SlideIR shape (will need a TimelineSlide model added):
      headline: str
      milestones: list[{label: str, date: str, detail: str | None}]
    """
    archetype = "timeline"

    def render(self, slide: Any, ir: Any, theme: Theme) -> None:
        c, t, s = theme.color, theme.type, theme.space
        set_slide_background(slide, c.background)

        # Accent strip
        add_rect(slide, 0, 0, 0.18, SLIDE_H, fill=c.primary)

        # Headline
        add_text(
            slide, s.margin + 0.2, 0.6, SLIDE_W - 2 * s.margin - 0.2, 1.4,
            ir.headline,
            font=t.head_family, size=t.h2, color=c.on_background,
            bold=True, line_spacing=1.1, tracking=-15,
        )

        milestones = ir.milestones[:5]  # cap at 5
        n = len(milestones)
        if n == 0:
            add_logo(slide, theme.logo_path, position="top-right", size=0.5)
            return

        # Layout: horizontal strip
        track_y = 4.2  # vertical center of the line
        margin_x = s.margin + 0.6
        track_w = SLIDE_W - 2 * margin_x

        # Connecting line (thin rect)
        add_rect(
            slide,
            margin_x, track_y - 0.02, track_w, 0.04,
            fill=c.rule,
        )

        # Calculate step positions
        col_w = track_w / n
        for i, ms in enumerate(milestones):
            cx = margin_x + col_w * (i + 0.5)

            # Date pill above the dot
            date_str = ms.get("date") if isinstance(ms, dict) else getattr(ms, "date", "")
            label = ms.get("label") if isinstance(ms, dict) else getattr(ms, "label", "")
            detail = ms.get("detail") if isinstance(ms, dict) else getattr(ms, "detail", None)

            # Date label (above)
            add_text(
                slide, cx - 1.0, track_y - 1.7, 2.0, 0.4, date_str,
                font=t.head_family, size=t.body_small, color=c.primary,
                bold=True, align=PP_ALIGN.CENTER, tracking=200,
            )

            # Filled dot — alternating size to emphasize current/key milestones
            dot_size = 0.5 if i == n - 1 else 0.4
            add_circle(
                slide, cx - dot_size / 2, track_y - dot_size / 2,
                dot_size, fill=c.primary,
            )
            # Inner dot
            inner = dot_size * 0.5
            add_circle(
                slide, cx - inner / 2, track_y - inner / 2,
                inner, fill=c.background,
            )

            # Label below the dot
            add_text(
                slide, cx - 1.2, track_y + 0.5, 2.4, 0.6, label,
                font=t.head_family, size=t.body, color=c.on_background,
                bold=True, align=PP_ALIGN.CENTER, line_spacing=1.2,
            )

            # Detail (optional, smaller)
            if detail:
                add_text(
                    slide, cx - 1.3, track_y + 1.15, 2.6, 1.0, detail,
                    font=t.body_family, size=t.body_small, color=c.muted,
                    align=PP_ALIGN.CENTER, line_spacing=1.4,
                )

        add_logo(slide, theme.logo_path, position="top-right", size=0.5)


# ---------------------------------------------------------------------------
# MetricsGrid — NEW archetype: 3 or 4 stat dashboard
# ---------------------------------------------------------------------------


class MetricsGridTemplate:
    """3 or 4 stats in a horizontal grid, each as a card with icon + big number.

    SlideIR shape (will need a MetricsGridSlide model added):
      headline: str
      metrics: list[{value: str, label: str, change: str | None, trend: 'up'|'down'|None}]
      supporting: str | None
    """
    archetype = "metrics_grid"

    def render(self, slide: Any, ir: Any, theme: Theme) -> None:
        c, t, s = theme.color, theme.type, theme.space
        set_slide_background(slide, c.background)

        # Accent strip
        add_rect(slide, 0, 0, 0.18, SLIDE_H, fill=c.primary)

        # Headline
        add_text(
            slide, s.margin + 0.2, 0.6, SLIDE_W - 2 * s.margin - 0.2, 1.4,
            ir.headline,
            font=t.head_family, size=t.h2, color=c.on_background,
            bold=True, line_spacing=1.1, tracking=-15,
        )

        metrics = ir.metrics[:4]
        n = len(metrics)
        if n == 0:
            add_logo(slide, theme.logo_path, position="top-right", size=0.5)
            return

        # Cards row
        cards_top = 2.6
        card_h = 3.6
        margin_x = s.margin + 0.2
        gutter = 0.3
        total_w = SLIDE_W - 2 * margin_x
        card_w = (total_w - gutter * (n - 1)) / n

        for i, m in enumerate(metrics):
            x = margin_x + i * (card_w + gutter)
            value = m.get("value") if isinstance(m, dict) else getattr(m, "value", "")
            label = m.get("label") if isinstance(m, dict) else getattr(m, "label", "")
            change = m.get("change") if isinstance(m, dict) else getattr(m, "change", None)
            trend = m.get("trend") if isinstance(m, dict) else getattr(m, "trend", None)

            # Card
            add_card(
                slide, x, cards_top, card_w, card_h,
                fill=c.surface,
                accent_color=c.primary,
            )

            # Icon at top of card
            icon_name = pick_icon(label)
            add_icon_circle(
                slide,
                cx=x + card_w / 2, cy=cards_top + 0.85,
                name=icon_name,
                diameter=0.85,
                bg_color=c.accent_soft,
                icon_color=c.primary,
            )

            # Big value — sized to fit card width; account for the fact
            # that "$4.2M" or "142%" both need to fit comfortably
            if len(value) <= 3:
                value_size = 56
            elif len(value) <= 5:
                value_size = 44
            elif len(value) <= 7:
                value_size = 36
            else:
                value_size = 28
            add_text(
                slide, x + 0.2, cards_top + 1.5, card_w - 0.4, 1.1,
                value,
                font=t.head_family, size=value_size, color=c.primary,
                bold=True, align=PP_ALIGN.CENTER, line_spacing=1.0, tracking=-30,
            )

            # Label
            add_text(
                slide, x + 0.3, cards_top + 2.65, card_w - 0.6, 0.7,
                label,
                font=t.head_family, size=t.body, color=c.on_background,
                bold=True, align=PP_ALIGN.CENTER, line_spacing=1.25,
            )

            # Change indicator (e.g., "+12% vs Q3")
            if change:
                trend_color = c.primary if trend in (None, "up") else c.muted
                trend_arrow = "↑ " if trend == "up" else ("↓ " if trend == "down" else "")
                add_text(
                    slide, x + 0.3, cards_top + card_h - 0.55, card_w - 0.6, 0.4,
                    f"{trend_arrow}{change}",
                    font=t.body_family, size=t.body_small, color=trend_color,
                    bold=True, align=PP_ALIGN.CENTER, tracking=50,
                )

        # Supporting line at bottom
        if getattr(ir, "supporting", None):
            add_text(
                slide, s.margin + 0.2, SLIDE_H - s.margin - 0.4,
                SLIDE_W - 2 * s.margin - 0.2, 0.4,
                ir.supporting,
                font=t.body_family, size=t.body_small, color=c.muted,
                italic=True,
            )

        add_logo(slide, theme.logo_path, position="top-right", size=0.5)
