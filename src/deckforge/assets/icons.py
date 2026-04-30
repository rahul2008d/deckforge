"""Lucide icon library — curated subset.

Lucide icons (MIT, hand-drawn, 24x24 viewBox, 2px stroke). We bundle a curated
subset of ~50 icons that cover the vast majority of business deck content.
Each is stored as an SVG path string; we wrap with stroke color at render time.

Why bundled and not generated: deterministic output, no API cost, no rate
limits, and these icons are the design system itself — every deck must look
visually consistent. AI-generated icons would break consistency.

Mapping content to icons happens in icon_map.py.
"""

# All paths assume 24x24 viewBox, designed for stroke (no fill).
# Source: lucide.dev (MIT License, https://github.com/lucide-icons/lucide)

ICONS: dict[str, str] = {
    # General
    "check": "M20 6 9 17l-5-5",
    "x": "M18 6 6 18 M6 6l12 12",
    "arrow-right": "M5 12h14 M12 5l7 7-7 7",
    "arrow-up": "M12 19V5 M5 12l7-7 7 7",
    "arrow-down": "M12 5v14 M5 12l7 7 7-7",

    # Business / metrics
    "trending-up": "M22 7 13.5 15.5l-5-5L2 17 M16 7h6v6",
    "trending-down": "M22 17 13.5 8.5l-5 5L2 7 M16 17h6v-6",
    "bar-chart": "M3 3v18h18 M7 16v-6 M11 16v-3 M15 16V8 M19 16v-9",
    "pie-chart": "M21.21 15.89A10 10 0 1 1 8 2.83 M22 12A10 10 0 0 0 12 2v10z",
    "target": "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0z M18 12a6 6 0 1 1-12 0 6 6 0 0 1 12 0z M14 12a2 2 0 1 1-4 0 2 2 0 0 1 4 0z",
    "dollar-sign": "M12 1v22 M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6",
    "percent": "M19 5 5 19 M6.5 9a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5z M17.5 20a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5z",

    # People / org
    "users": "M16 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2 M12.5 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0z M22 21v-2a4 4 0 0 0-3-3.87 M16 3.13a4 4 0 0 1 0 7.75",
    "user": "M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2 M16 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0z",
    "user-plus": "M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2 M14 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0z M19 8v6 M22 11h-6",
    "briefcase": "M20 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2z M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16",
    "building": "M3 21h18 M5 21V7l8-4v18 M19 21V11l-6-4",

    # Product / tech
    "rocket": "M4.5 16.5c-1.5 1.26-2 5-2 5s3.74-.5 5-2c.71-.84.7-2.13-.09-2.91a2.18 2.18 0 0 0-2.91-.09z M12 15l-3-3a22 22 0 0 1 2-3.95A12.88 12.88 0 0 1 22 2c0 2.72-.78 7.5-6 11a22.35 22.35 0 0 1-4 2z M9 12H4s.55-3.03 2-4c1.62-1.08 5 0 5 0 M12 15v5s3.03-.55 4-2c1.08-1.62 0-5 0-5",
    "zap": "M13 2 3 14h9l-1 8 10-12h-9l1-8z",
    "code": "m16 18 6-6-6-6 M8 6l-6 6 6 6",
    "database": "M21 5c0 1.66-4 3-9 3S3 6.66 3 5s4-3 9-3 9 1.34 9 3z M21 12c0 1.66-4 3-9 3s-9-1.34-9-3 M21 5v14c0 1.66-4 3-9 3s-9-1.34-9-3V5",
    "globe": "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0z M2 12h20 M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z",
    "smartphone": "M17 2H7a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V4a2 2 0 0 0-2-2z M12 18h.01",
    "laptop": "M2 19h20 M5 19V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v14",
    "cloud": "M17.5 19a4.5 4.5 0 1 0 0-9 .65.65 0 0 0-.13 0 7 7 0 1 0-13.4 3",

    # Communication
    "mail": "M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z M22 6l-10 7L2 6",
    "message-circle": "M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z",
    "phone": "M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z",
    "send": "m22 2-7 20-4-9-9-4 20-7z",

    # Quality / status
    "shield": "M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z",
    "shield-check": "M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z M9 12l2 2 4-4",
    "alert-circle": "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0z M12 8v4 M12 16h.01",
    "info": "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0z M12 16v-4 M12 8h.01",
    "star": "m12 2 3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z",
    "award": "M12 2a7 7 0 1 0 0 14 7 7 0 0 0 0-14z M8.21 13.89 7 23l5-3 5 3-1.21-9.12",

    # Time / calendar
    "calendar": "M19 4H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6a2 2 0 0 0-2-2z M16 2v4 M8 2v4 M3 10h18",
    "clock": "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0z M12 6v6l4 2",

    # Operations
    "settings": "M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z",
    "tool": "M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z",
    "package": "M16.5 9.4 7.5 4.21 M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z M3.27 6.96 12 12.01l8.73-5.05 M12 22.08V12",
    "layers": "m12 2 10 5-10 5L2 7l10-5z M2 17l10 5 10-5 M2 12l10 5 10-5",

    # Strategy / ideas
    "lightbulb": "M9 18h6 M10 22h4 M15.09 14c.18-.98.65-1.74 1.41-2.5A4.65 4.65 0 0 0 18 8 6 6 0 0 0 6 8c0 1 .23 2.23 1.5 3.5A4.61 4.61 0 0 1 8.91 14",
    "compass": "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0z m4-9-3 9-9 3 3-9 9-3z",
    "flag": "M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1z M4 22V15",
    "map-pin": "M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z M15 10a3 3 0 1 1-6 0 3 3 0 0 1 6 0z",
    "key": "m21 2-2 2 m15.5 7.5 3 3L22 6l-3-3-2.5 2.5L18 7l-2 2 m9.5 11.5a4 4 0 1 1-7-7 m9.5 11.5L15 9 m9.5 11.5L8 18l-3-3-3 3 1 1 2-2 7 7 4-3z",

    # Quality / data
    "search": "M21 21l-6-6 m17 11a8 8 0 1 1-16 0 8 8 0 0 1 16 0z",
    "filter": "M22 3H2l8 9.46V19l4 2v-8.54L22 3z",
    "book-open": "M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z",
    "bookmark": "m19 21-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v16z",

    # Default fallback
    "circle": "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0z",
}


def get_icon_path(name: str) -> str:
    """Return the SVG path data for the named icon, or fallback."""
    return ICONS.get(name, ICONS["circle"])


def render_icon_svg(name: str, color: str, size: int = 24, stroke_width: float = 2.0) -> str:
    """Render a complete <svg> string for the named icon in the given hex color."""
    path = get_icon_path(name)
    color_hex = color if color.startswith("#") else f"#{color}"
    # Split path by 'M' to handle multi-path icons (each subpath needs its own d)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="0 0 24 24" fill="none" stroke="{color_hex}" '
        f'stroke-width="{stroke_width}" stroke-linecap="round" stroke-linejoin="round">'
        f'<path d="{path}"/></svg>'
    )
