"""Drawing primitives — the visual vocabulary.

These are the building blocks every template composes. Five primitives:
  - rounded_card: a colored surface with optional accent top border
  - icon_circle: filled colored circle with a Lucide icon centered
  - accent_strip: a thin vertical color bar for slide-edge treatment
  - gradient_block: linear gradient fill (rectangle background)
  - text_block: typography helper with strict spacing control

All drawing is in inches. Slide is 13.333 x 7.5 (16:9).

The icon_circle implementation: python-pptx doesn't render SVG natively, so we
rasterize the icon SVG to a PNG with Pillow + a tiny SVG path renderer (just
moveto/lineto/curveto/arcto from Lucide's path syntax). Cached per (name, color,
size) so each unique icon is computed once per deck.
"""

from __future__ import annotations

import io
import math
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import nsmap, qn
from pptx.util import Emu, Inches, Pt
from lxml import etree

from ..assets.icons import get_icon_path


def _rgb(hex_str: str) -> RGBColor:
    """Convert a hex string (with or without #) to RGBColor."""
    return RGBColor.from_string(hex_str.lstrip("#"))


def _hex_to_tuple(hex_str: str) -> tuple[int, int, int]:
    h = hex_str.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


# ---------------------------------------------------------------------------
# Text block
# ---------------------------------------------------------------------------


def add_text(
    slide: Any,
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
) -> Any:
    """Add a text box with strict typography control. Returns the shape."""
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


# ---------------------------------------------------------------------------
# Shapes
# ---------------------------------------------------------------------------


def add_rect(
    slide: Any,
    x: float,
    y: float,
    w: float,
    h: float,
    *,
    fill: str | None,
    line: str | None = None,
    line_width: float = 1.0,
    rounded: bool = False,
) -> Any:
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        shape.fill.background()
    else:
        shape.fill.solid()
        shape.fill.fore_color.rgb = _rgb(fill)
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = _rgb(line)
        shape.line.width = Pt(line_width)
    shape.shadow.inherit = False
    if rounded:
        # Set the corner radius adjustment (0.05 = subtle, 0.2 = pronounced)
        shape.adjustments[0] = 0.06
    return shape


def add_circle(
    slide: Any,
    x: float,
    y: float,
    diameter: float,
    *,
    fill: str,
    line: str | None = None,
) -> Any:
    shape = slide.shapes.add_shape(
        MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(diameter), Inches(diameter)
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = _rgb(fill)
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = _rgb(line)
    shape.shadow.inherit = False
    return shape


def add_accent_strip(slide: Any, *, color: str, side: str = "left", width: float = 0.18) -> Any:
    """Vertical strip down one edge of the slide — a signature element."""
    SLIDE_W = 13.333
    SLIDE_H = 7.5
    if side == "left":
        return add_rect(slide, 0, 0, width, SLIDE_H, fill=color)
    elif side == "right":
        return add_rect(slide, SLIDE_W - width, 0, width, SLIDE_H, fill=color)
    elif side == "top":
        return add_rect(slide, 0, 0, SLIDE_W, width, fill=color)
    else:  # bottom
        return add_rect(slide, 0, SLIDE_H - width, SLIDE_W, width, fill=color)


def add_corner_block(
    slide: Any,
    *,
    color: str,
    corner: str = "top-right",
    size: float = 3.0,
) -> Any:
    """A square color block in a corner — strong visual anchor for hero slides."""
    SLIDE_W = 13.333
    SLIDE_H = 7.5
    if corner == "top-right":
        return add_rect(slide, SLIDE_W - size, 0, size, size, fill=color)
    elif corner == "top-left":
        return add_rect(slide, 0, 0, size, size, fill=color)
    elif corner == "bottom-right":
        return add_rect(slide, SLIDE_W - size, SLIDE_H - size, size, size, fill=color)
    else:  # bottom-left
        return add_rect(slide, 0, SLIDE_H - size, size, size, fill=color)


def add_half_bleed(slide: Any, *, color: str, side: str = "left", width: float | None = None) -> Any:
    """Half-screen color block — title/section slide hero treatment."""
    SLIDE_W = 13.333
    SLIDE_H = 7.5
    w = width if width is not None else SLIDE_W * 0.42
    if side == "left":
        return add_rect(slide, 0, 0, w, SLIDE_H, fill=color)
    return add_rect(slide, SLIDE_W - w, 0, w, SLIDE_H, fill=color)


# ---------------------------------------------------------------------------
# Cards — rounded rect with optional accent top border
# ---------------------------------------------------------------------------


def add_card(
    slide: Any,
    x: float,
    y: float,
    w: float,
    h: float,
    *,
    fill: str,
    accent_color: str | None = None,
    accent_height: float = 0.08,
) -> tuple[Any, Any | None]:
    """A rounded card. Returns (card_shape, accent_shape).

    Accent is a thin colored top border that gives cards a tight 'pill at top'
    look. Set accent_color=None for a plain card.
    """
    card = add_rect(slide, x, y, w, h, fill=fill, rounded=True)
    accent = None
    if accent_color:
        accent = add_rect(slide, x + 0.1, y, w - 0.2, accent_height, fill=accent_color)
    return card, accent


# ---------------------------------------------------------------------------
# Gradient — linear gradient fill on a shape
# ---------------------------------------------------------------------------


def add_gradient_rect(
    slide: Any,
    x: float,
    y: float,
    w: float,
    h: float,
    *,
    color_a: str,
    color_b: str,
    angle: int = 0,
) -> Any:
    """Rectangle with a linear gradient fill from color_a to color_b.

    Angle in degrees: 0 = left-to-right, 90 = top-to-bottom.
    python-pptx doesn't expose gradients directly; we write the OOXML.
    """
    shape = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h)
    )
    shape.line.fill.background()
    shape.shadow.inherit = False

    # Replace the solid fill with a gradient fill in OOXML
    sp = shape._element
    spPr = sp.find(qn("p:spPr"))

    # Remove existing fill
    for tag in ("a:solidFill", "a:gradFill", "a:noFill", "a:blipFill", "a:pattFill"):
        existing = spPr.find(qn(tag))
        if existing is not None:
            spPr.remove(existing)

    # PPTX angles are in 1/60000ths of a degree
    pptx_angle = (angle * 60000) % (360 * 60000)
    a_ns = "http://schemas.openxmlformats.org/drawingml/2006/main"

    grad = etree.SubElement(spPr, qn("a:gradFill"), {"flip": "none", "rotWithShape": "1"})
    gsLst = etree.SubElement(grad, qn("a:gsLst"))

    gs0 = etree.SubElement(gsLst, qn("a:gs"), {"pos": "0"})
    etree.SubElement(gs0, qn("a:srgbClr"), {"val": color_a.lstrip("#").upper()})

    gs1 = etree.SubElement(gsLst, qn("a:gs"), {"pos": "100000"})
    etree.SubElement(gs1, qn("a:srgbClr"), {"val": color_b.lstrip("#").upper()})

    etree.SubElement(grad, qn("a:lin"), {"ang": str(pptx_angle), "scaled": "0"})

    # Move gradient to correct position in spPr (after geometry)
    spPr.append(grad)

    return shape


def set_slide_background(slide: Any, hex_color: str) -> None:
    """Solid fill on the slide background."""
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = _rgb(hex_color)


def set_slide_gradient_background(
    slide: Any, color_a: str, color_b: str, *, angle: int = 135
) -> None:
    """Gradient slide background — covers the whole slide.

    We can't gradient the slide bg directly in python-pptx, so we set a flat
    fill matching color_a then place a gradient rect over the full slide.
    """
    set_slide_background(slide, color_a)
    add_gradient_rect(slide, 0, 0, 13.333, 7.5, color_a=color_a, color_b=color_b, angle=angle)


# ---------------------------------------------------------------------------
# Icon rendering — SVG path → PNG at fixed size, cached
# ---------------------------------------------------------------------------


_ICON_CACHE_DIR: Path | None = None


def _icon_cache_dir() -> Path:
    global _ICON_CACHE_DIR
    if _ICON_CACHE_DIR is None:
        d = Path("/tmp/deckforge_icons")
        d.mkdir(parents=True, exist_ok=True)
        _ICON_CACHE_DIR = d
    return _ICON_CACHE_DIR


@lru_cache(maxsize=512)
def _render_icon_png(icon_name: str, color_hex: str, size_px: int = 256) -> Path:
    """Rasterize an icon SVG path to a PNG. Cached on disk by (name, color, size).

    We write a tiny SVG file and let Pillow render it — but Pillow can't render
    SVG natively. So instead we parse the path, convert to a list of polyline
    segments, and draw them with Pillow's stroke. This handles M/L/C/A/Z which
    is what Lucide uses.
    """
    from ..assets.icons import get_icon_path

    cache_path = _icon_cache_dir() / f"{icon_name}_{color_hex.lstrip('#')}_{size_px}.png"
    if cache_path.exists():
        return cache_path

    # Try the simple approach: write the SVG and use Pillow + cairo if available.
    # Falls back to manual path rasterization.
    path_data = get_icon_path(icon_name)
    img = _rasterize_lucide_path(path_data, color_hex, size_px)
    img.save(cache_path, "PNG")
    return cache_path


def _rasterize_lucide_path(
    path_data: str, color_hex: str, size_px: int, stroke_width: float = 2.0
) -> Image.Image:
    """Manually rasterize a Lucide SVG path string.

    Lucide paths use M (move), L (line), C (cubic bezier), A (arc), Z (close).
    Coordinates are in 24x24 viewBox space. We scale to size_px and draw with
    Pillow.

    Renders at 2x then downsizes with Lanczos for smooth antialiased lines —
    Pillow's draw.line is jagged otherwise.
    """
    # Render at 2x for supersampling
    super_size = size_px * 2
    img = Image.new("RGBA", (super_size, super_size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    color = _hex_to_tuple(color_hex) + (255,)
    scale = super_size / 24.0
    sw = max(1, int(round(stroke_width * scale * 0.7)))

    cx, cy = 0.0, 0.0  # current point
    start_x, start_y = 0.0, 0.0  # subpath start (for Z)
    last_ctl: tuple[float, float] | None = None  # for smooth curves

    # Tokenize: split on commands and numbers (handles .5, -.5, 1.5, -1.5e-3 etc).
    tokens = re.findall(
        r"[MmLlHhVvCcSsQqTtAaZz]|-?(?:\d+\.\d+|\.\d+|\d+)(?:[eE][+-]?\d+)?",
        path_data,
    )
    i = 0
    last_cmd: str | None = None

    def _to_px(x: float, y: float) -> tuple[float, float]:
        return x * scale, y * scale

    def _draw_line(x0, y0, x1, y1):
        draw.line([_to_px(x0, y0), _to_px(x1, y1)], fill=color, width=sw)

    def _draw_cubic(x0, y0, c1x, c1y, c2x, c2y, x1, y1, steps=24):
        prev = _to_px(x0, y0)
        for s in range(1, steps + 1):
            t = s / steps
            mt = 1 - t
            bx = mt**3 * x0 + 3 * mt**2 * t * c1x + 3 * mt * t**2 * c2x + t**3 * x1
            by = mt**3 * y0 + 3 * mt**2 * t * c1y + 3 * mt * t**2 * c2y + t**3 * y1
            cur = _to_px(bx, by)
            draw.line([prev, cur], fill=color, width=sw)
            prev = cur

    def _draw_arc(x0, y0, rx, ry, x_axis_rot, large_arc, sweep, x1, y1, steps=32):
        # Convert SVG arc to center parameterization
        if rx == 0 or ry == 0:
            _draw_line(x0, y0, x1, y1)
            return
        rx, ry = abs(rx), abs(ry)
        phi = math.radians(x_axis_rot)
        cos_phi, sin_phi = math.cos(phi), math.sin(phi)

        dx = (x0 - x1) / 2
        dy = (y0 - y1) / 2
        x1p = cos_phi * dx + sin_phi * dy
        y1p = -sin_phi * dx + cos_phi * dy

        rx_sq = rx * rx
        ry_sq = ry * ry
        x1p_sq = x1p * x1p
        y1p_sq = y1p * y1p

        radii_check = x1p_sq / rx_sq + y1p_sq / ry_sq
        if radii_check > 1:
            scale_factor = math.sqrt(radii_check)
            rx *= scale_factor
            ry *= scale_factor
            rx_sq = rx * rx
            ry_sq = ry * ry

        sign = -1 if large_arc == sweep else 1
        sq = max(0, (rx_sq * ry_sq - rx_sq * y1p_sq - ry_sq * x1p_sq) /
                    (rx_sq * y1p_sq + ry_sq * x1p_sq))
        coef = sign * math.sqrt(sq)
        cxp = coef * (rx * y1p / ry)
        cyp = coef * -(ry * x1p / rx)

        cxc = cos_phi * cxp - sin_phi * cyp + (x0 + x1) / 2
        cyc = sin_phi * cxp + cos_phi * cyp + (y0 + y1) / 2

        def _angle(ux, uy, vx, vy):
            dot = ux * vx + uy * vy
            nrm = math.sqrt((ux*ux + uy*uy) * (vx*vx + vy*vy))
            angle = math.acos(max(-1, min(1, dot / nrm)))
            if ux * vy - uy * vx < 0:
                angle = -angle
            return angle

        theta1 = _angle(1, 0, (x1p - cxp) / rx, (y1p - cyp) / ry)
        delta_theta = _angle(
            (x1p - cxp) / rx, (y1p - cyp) / ry,
            (-x1p - cxp) / rx, (-y1p - cyp) / ry,
        )
        if not sweep and delta_theta > 0:
            delta_theta -= 2 * math.pi
        elif sweep and delta_theta < 0:
            delta_theta += 2 * math.pi

        prev = _to_px(x0, y0)
        for s in range(1, steps + 1):
            t = s / steps
            theta = theta1 + delta_theta * t
            ax = math.cos(theta) * rx
            ay = math.sin(theta) * ry
            px = cos_phi * ax - sin_phi * ay + cxc
            py = sin_phi * ax + cos_phi * ay + cyc
            cur = _to_px(px, py)
            draw.line([prev, cur], fill=color, width=sw)
            prev = cur

    while i < len(tokens):
        t = tokens[i]
        if t in "MmLlHhVvCcSsQqTtAaZz":
            cmd = t
            i += 1
            last_cmd = cmd
        else:
            cmd = last_cmd or "M"

        if cmd in ("M", "m"):
            x = float(tokens[i]); y = float(tokens[i+1]); i += 2
            if cmd == "m":
                x += cx; y += cy
            cx, cy = x, y
            start_x, start_y = cx, cy
            last_cmd = "L" if cmd == "M" else "l"

        elif cmd in ("L", "l"):
            x = float(tokens[i]); y = float(tokens[i+1]); i += 2
            if cmd == "l":
                x += cx; y += cy
            _draw_line(cx, cy, x, y)
            cx, cy = x, y

        elif cmd in ("H", "h"):
            x = float(tokens[i]); i += 1
            if cmd == "h":
                x += cx
            _draw_line(cx, cy, x, cy)
            cx = x

        elif cmd in ("V", "v"):
            y = float(tokens[i]); i += 1
            if cmd == "v":
                y += cy
            _draw_line(cx, cy, cx, y)
            cy = y

        elif cmd in ("C", "c"):
            c1x = float(tokens[i]); c1y = float(tokens[i+1])
            c2x = float(tokens[i+2]); c2y = float(tokens[i+3])
            x = float(tokens[i+4]); y = float(tokens[i+5])
            i += 6
            if cmd == "c":
                c1x += cx; c1y += cy
                c2x += cx; c2y += cy
                x += cx; y += cy
            _draw_cubic(cx, cy, c1x, c1y, c2x, c2y, x, y)
            last_ctl = (c2x, c2y)
            cx, cy = x, y

        elif cmd in ("S", "s"):
            # Smooth cubic — reflect last control
            if last_ctl is not None and last_cmd in ("C", "c", "S", "s"):
                c1x = 2 * cx - last_ctl[0]
                c1y = 2 * cy - last_ctl[1]
            else:
                c1x, c1y = cx, cy
            c2x = float(tokens[i]); c2y = float(tokens[i+1])
            x = float(tokens[i+2]); y = float(tokens[i+3])
            i += 4
            if cmd == "s":
                c2x += cx; c2y += cy
                x += cx; y += cy
            _draw_cubic(cx, cy, c1x, c1y, c2x, c2y, x, y)
            last_ctl = (c2x, c2y)
            cx, cy = x, y

        elif cmd in ("A", "a"):
            rx = float(tokens[i]); ry = float(tokens[i+1])
            xrot = float(tokens[i+2])
            large = bool(int(float(tokens[i+3])))
            sweep = bool(int(float(tokens[i+4])))
            x = float(tokens[i+5]); y = float(tokens[i+6])
            i += 7
            if cmd == "a":
                x += cx; y += cy
            _draw_arc(cx, cy, rx, ry, xrot, large, sweep, x, y)
            cx, cy = x, y

        elif cmd in ("Z", "z"):
            _draw_line(cx, cy, start_x, start_y)
            cx, cy = start_x, start_y

        else:
            # Unknown command — skip a token to avoid infinite loop
            i += 1

    # Downsize with Lanczos for smooth antialiased result
    return img.resize((size_px, size_px), Image.LANCZOS)


def add_icon(
    slide: Any,
    x: float,
    y: float,
    *,
    name: str,
    color: str,
    size: float = 0.4,
) -> Any:
    """Place a Lucide icon at (x, y) with given size in inches and color hex."""
    size_px = max(64, int(size * 200))  # high-DPI: ~200dpi
    png_path = _render_icon_png(name, color, size_px)
    return slide.shapes.add_picture(
        str(png_path), Inches(x), Inches(y), width=Inches(size), height=Inches(size)
    )


def add_icon_circle(
    slide: Any,
    cx: float,
    cy: float,
    *,
    name: str,
    diameter: float = 0.8,
    bg_color: str,
    icon_color: str,
    icon_scale: float = 0.55,
) -> None:
    """A filled circle with an icon centered inside. The signature element."""
    add_circle(slide, cx - diameter / 2, cy - diameter / 2, diameter, fill=bg_color)
    icon_size = diameter * icon_scale
    add_icon(
        slide,
        cx - icon_size / 2,
        cy - icon_size / 2,
        name=name,
        color=icon_color,
        size=icon_size,
    )


# ---------------------------------------------------------------------------
# Pill — small rounded label
# ---------------------------------------------------------------------------


def add_pill(
    slide: Any,
    x: float,
    y: float,
    text: str,
    *,
    bg_color: str,
    text_color: str,
    font: str,
    size: int = 10,
    padding: float = 0.18,
    height: float = 0.34,
) -> Any:
    """Small rounded label — for tags, eyebrows, status indicators."""
    # Estimate width — bold + tracked chars are wider; err on the side of more space
    width = max(0.9, len(text) * 0.11 + padding * 2)
    pill = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        Inches(x), Inches(y), Inches(width), Inches(height),
    )
    pill.fill.solid()
    pill.fill.fore_color.rgb = _rgb(bg_color)
    pill.line.fill.background()
    pill.shadow.inherit = False
    pill.adjustments[0] = 0.5  # full pill rounding

    add_text(
        slide, x, y, width, height, text,
        font=font, size=size, color=text_color,
        bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
        tracking=200,
    )
    return pill


# ---------------------------------------------------------------------------
# Logo — optional deck branding (resolved vs project root)
# ---------------------------------------------------------------------------

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
_SLIDE_W_IN = 13.333
_SLIDE_H_IN = 7.5


def add_logo(
    slide: Any,
    logo_path: str | None,
    *,
    position: str = "top-right",
    size: float = 0.5,
    margin: float = 0.4,
) -> None:
    """Place a logo in a corner. Relative paths resolve to the project root.

    No-ops if path is missing, file missing, or add_picture fails.
    """
    if not logo_path:
        return

    raw = Path(logo_path)
    path = raw if raw.is_absolute() else (_PROJECT_ROOT / raw)
    try:
        path = path.resolve()
    except (OSError, ValueError):
        return
    if not path.is_file():
        return

    if position == "top-left":
        x, y = margin, margin
    elif position == "top-right":
        x, y = _SLIDE_W_IN - margin - size, margin
    elif position == "bottom-left":
        x, y = margin, _SLIDE_H_IN - margin - size
    elif position == "bottom-right":
        x, y = _SLIDE_W_IN - margin - size, _SLIDE_H_IN - margin - size
    else:
        x, y = _SLIDE_W_IN - margin - size, margin

    try:
        slide.shapes.add_picture(str(path), Inches(x), Inches(y), height=Inches(size))
    except (FileNotFoundError, OSError, ValueError):
        pass
