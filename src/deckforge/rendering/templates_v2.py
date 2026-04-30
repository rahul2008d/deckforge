"""v2 templates — modern SaaS visual language.

Three templates demonstrating the new visual vocabulary:
  - TitleTemplate: half-bleed gradient block, oversized type, asymmetric
  - BulletsTemplate: 3-column card grid with icons (no more dashes)
  - SingleStatTemplate: huge stat with surrounding visual context, accent block

Same SlideIR contract as v1 — drop-in replacement.
"""

from __future__ import annotations

from typing import Any

from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

from ..assets import pick_icon
from ..slide_ir import BulletsSlide, SingleStatSlide, TitleSlide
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
    set_slide_gradient_background,
    _rgb,
)

SLIDE_W = 13.333
SLIDE_H = 7.5


# ---------------------------------------------------------------------------
# Title — gradient half-bleed, oversized type, brand mark prominent
# ---------------------------------------------------------------------------


class TitleTemplate:
    archetype = "title"

    def render(self, slide: Any, ir: TitleSlide, theme: Theme) -> None:
        c, t, s = theme.color, theme.type, theme.space

        # Background: subtle off-white surface
        set_slide_background(slide, c.background)

        # Half-bleed gradient block on the right (brand colors fading)
        bleed_w = SLIDE_W * 0.42
        add_gradient_rect(
            slide,
            SLIDE_W - bleed_w, 0, bleed_w, SLIDE_H,
            color_a=c.primary,
            color_b=c.secondary,
            angle=135,
        )

        # Decorative dot in the bleed area — brand visual flourish
        add_circle(slide, SLIDE_W - 1.4, 0.7, 0.6, fill=c.background)
        add_circle(slide, SLIDE_W - 1.2, 0.9, 0.2, fill=c.primary)

        # Eyebrow pill at top-left
        if ir.eyebrow:
            add_pill(
                slide, s.margin, s.margin, ir.eyebrow,
                bg_color=c.accent_soft,
                text_color=c.primary,
                font=t.head_family,
                size=t.eyebrow,
            )

        # Headline — left-aligned, oversized, takes most of the slide
        text_w = SLIDE_W - bleed_w - s.margin * 2 - 0.3
        add_text(
            slide, s.margin, 2.4, text_w, 2.8,
            ir.headline,
            font=t.head_family, size=t.h1 + 8, color=c.on_background,
            bold=True, line_spacing=1.05, tracking=-25,
        )

        # Subtitle
        if ir.subtitle:
            add_text(
                slide, s.margin, 5.4, text_w, 1.0,
                ir.subtitle,
                font=t.body_family, size=t.h3, color=c.muted,
                line_spacing=1.35,
            )

        # Presenter at bottom — moved further down with own clear zone
        if ir.presenter:
            # Small accent dash above the presenter line for visual weight
            add_rect(slide, s.margin, SLIDE_H - 0.85, 0.4, 0.04, fill=c.primary)
            add_text(
                slide, s.margin, SLIDE_H - 0.7, text_w, 0.5,
                ir.presenter,
                font=t.body_family, size=t.body, color=c.on_background,
                bold=True, tracking=-5,
            )


# ---------------------------------------------------------------------------
# Bullets — 3-column card grid, picks layout based on count
# ---------------------------------------------------------------------------


class BulletsTemplate:
    archetype = "bullets"

    def render(self, slide: Any, ir: BulletsSlide, theme: Theme) -> None:
        c, t, s = theme.color, theme.type, theme.space
        set_slide_background(slide, c.background)

        # Thin accent strip on the left edge — brand signature
        add_rect(slide, 0, 0, 0.18, SLIDE_H, fill=c.primary)

        # Headline
        add_text(
            slide, s.margin + 0.2, 0.7, SLIDE_W - 2 * s.margin - 0.2, 1.4,
            ir.headline,
            font=t.head_family, size=t.h2, color=c.on_background,
            bold=True, line_spacing=1.1, tracking=-15,
        )

        # Pick layout by bullet count
        n = len(ir.bullets)
        if n <= 3:
            self._render_three_column(slide, ir, theme)
        elif n == 4:
            self._render_two_by_two(slide, ir, theme)
        else:
            self._render_two_column(slide, ir, theme)

        # Supporting line at bottom
        if ir.supporting:
            add_text(
                slide, s.margin + 0.2, SLIDE_H - s.margin - 0.5,
                SLIDE_W - 2 * s.margin - 0.2, 0.4,
                ir.supporting,
                font=t.body_family, size=t.body_small, color=c.muted,
                italic=True,
            )

        add_logo(slide, theme.logo_path, position="top-right", size=0.5)

    def _render_three_column(self, slide, ir: BulletsSlide, theme: Theme) -> None:
        """1-3 bullets → side-by-side cards with big icons."""
        c, t, s = theme.color, theme.type, theme.space
        n = len(ir.bullets)

        cards_top = 2.5
        card_h = 3.6
        margin_x = s.margin + 0.2
        gutter = 0.35
        total_w = SLIDE_W - 2 * margin_x
        card_w = (total_w - gutter * (n - 1)) / n

        for i, bullet in enumerate(ir.bullets):
            x = margin_x + i * (card_w + gutter)
            # Card with accent top border
            add_card(
                slide, x, cards_top, card_w, card_h,
                fill=c.surface,
                accent_color=c.primary,
            )
            # Icon circle — large, sits at top of card
            icon_name = pick_icon(bullet)
            add_icon_circle(
                slide,
                cx=x + card_w / 2, cy=cards_top + 1.0,
                name=icon_name,
                diameter=1.0,
                bg_color=c.primary,
                icon_color=c.on_primary,
            )
            # Bullet text
            add_text(
                slide, x + 0.4, cards_top + 1.8, card_w - 0.8, card_h - 2.0,
                bullet,
                font=t.head_family, size=t.body + 1, color=c.on_background,
                bold=True, line_spacing=1.35, align=PP_ALIGN.CENTER,
            )

    def _render_two_by_two(self, slide, ir: BulletsSlide, theme: Theme) -> None:
        """4 bullets → 2x2 grid of cards."""
        c, t, s = theme.color, theme.type, theme.space
        cards_top = 2.5
        card_h = 1.85
        margin_x = s.margin + 0.2
        gutter = 0.3
        total_w = SLIDE_W - 2 * margin_x
        card_w = (total_w - gutter) / 2
        row_gap = 0.25

        for i, bullet in enumerate(ir.bullets):
            row = i // 2
            col = i % 2
            x = margin_x + col * (card_w + gutter)
            y = cards_top + row * (card_h + row_gap)
            add_card(
                slide, x, y, card_w, card_h,
                fill=c.surface,
                accent_color=c.primary,
            )
            # Icon at left
            icon_name = pick_icon(bullet)
            add_icon_circle(
                slide,
                cx=x + 0.65, cy=y + card_h / 2,
                name=icon_name,
                diameter=0.7,
                bg_color=c.primary,
                icon_color=c.on_primary,
            )
            # Bullet text
            add_text(
                slide, x + 1.2, y + 0.3, card_w - 1.4, card_h - 0.6,
                bullet,
                font=t.body_family, size=t.body, color=c.on_background,
                bold=False, line_spacing=1.35, anchor=MSO_ANCHOR.MIDDLE,
            )

    def _render_two_column(self, slide, ir: BulletsSlide, theme: Theme) -> None:
        """5-6 bullets → 2-column dense list with icons."""
        c, t, s = theme.color, theme.type, theme.space
        bullets = ir.bullets
        n = len(bullets)
        rows_per_col = (n + 1) // 2
        list_top = 2.5
        list_h = 4.0
        row_h = list_h / rows_per_col
        margin_x = s.margin + 0.2
        gutter = 0.6
        col_w = (SLIDE_W - 2 * margin_x - gutter) / 2

        # Row-major: 1,2 top row across columns, 3,4 next, etc.
        for i, bullet in enumerate(bullets):
            col = i % 2
            row = i // 2
            x = margin_x + col * (col_w + gutter)
            y = list_top + row * row_h

            icon_name = pick_icon(bullet)
            add_icon_circle(
                slide,
                cx=x + 0.3, cy=y + 0.3,
                name=icon_name,
                diameter=0.55,
                bg_color=c.accent_soft,
                icon_color=c.primary,
            )
            add_text(
                slide, x + 0.75, y + 0.05, col_w - 0.85, row_h - 0.1,
                bullet,
                font=t.body_family, size=t.body, color=c.on_background,
                line_spacing=1.4, anchor=MSO_ANCHOR.TOP,
            )


# ---------------------------------------------------------------------------
# SingleStat — hero number with full visual treatment
# ---------------------------------------------------------------------------


class SingleStatTemplate:
    archetype = "single_stat"

    def render(self, slide: Any, ir: SingleStatSlide, theme: Theme) -> None:
        c, t, s = theme.color, theme.type, theme.space
        set_slide_background(slide, c.background)

        # Right-side gradient block (covers ~40% of slide)
        bleed_w = SLIDE_W * 0.40
        add_gradient_rect(
            slide,
            SLIDE_W - bleed_w, 0, bleed_w, SLIDE_H,
            color_a=c.primary,
            color_b=c.secondary,
            angle=160,
        )

        # The stat — left side, oversized
        text_w = SLIDE_W - bleed_w - s.margin - 0.5
        # Determine font size: shorter values get even bigger, longer get smaller
        # to prevent wrapping. These thresholds were tuned visually.
        value_len = len(ir.value)
        if value_len <= 2:
            value_size = 220
        elif value_len <= 3:
            value_size = 180
        elif value_len <= 5:
            value_size = 140
        elif value_len <= 7:
            value_size = 110
        else:
            value_size = 90

        # Eyebrow pill above the stat
        eyebrow_text = "KEY METRIC"
        add_pill(
            slide, s.margin, 1.2, eyebrow_text,
            bg_color=c.accent_soft,
            text_color=c.primary,
            font=t.head_family,
            size=t.eyebrow,
        )

        # Pick an icon based on the label
        icon_name = pick_icon(ir.label)

        # Big value
        add_text(
            slide, s.margin, 1.8, text_w, 3.0,
            ir.value,
            font=t.head_family, size=value_size, color=c.primary,
            bold=True, line_spacing=1.0, tracking=-100,
        )

        # Label underneath
        add_text(
            slide, s.margin, 4.9, text_w, 0.8,
            ir.label,
            font=t.head_family, size=t.h3 + 2, color=c.on_background,
            bold=True, line_spacing=1.2, tracking=-10,
        )

        # Supporting text on right side (over the gradient)
        if ir.supporting:
            right_pad = 0.5
            right_x = SLIDE_W - bleed_w + right_pad
            right_w = bleed_w - 2 * right_pad
            # Icon at top of right section
            add_icon_circle(
                slide,
                cx=right_x + 0.5, cy=1.4,
                name=icon_name,
                diameter=1.0,
                bg_color=c.background,
                icon_color=c.primary,
            )
            add_text(
                slide, right_x, 2.5, right_w, 4.0,
                ir.supporting,
                font=t.body_family, size=t.body, color=c.on_primary,
                line_spacing=1.5,
            )

        # Attribution at bottom-left
        if ir.attribution:
            add_text(
                slide, s.margin, SLIDE_H - s.margin - 0.35, text_w, 0.3,
                f"Source: {ir.attribution.text}",
                font=t.body_family, size=t.caption, color=c.muted,
                italic=True,
            )

        add_logo(slide, theme.logo_path, position="top-right", size=0.5)
