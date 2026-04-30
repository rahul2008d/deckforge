"""Theme — brand inputs and deterministically derived design tokens.

The user supplies primary, secondary, background, fonts, optional logo, and a
'personality'. We derive everything else: contrast-safe text colors, surface
tints, type ramp, spacing, motion intensity. Determinism matters for caching
and predictable regeneration.
"""

from typing import Annotated, Literal, Self

from pydantic import BaseModel, Field, field_validator


type Personality = Literal[
    "calm_editorial",
    "confident_corporate",
    "energetic_startup",
    "bold_editorial",
]


# ---------------------------------------------------------------------------
# Color helpers
# ---------------------------------------------------------------------------


def _hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _rgb_to_hex(r: int, g: int, b: int) -> str:
    return f"{r:02X}{g:02X}{b:02X}"


def _relative_luminance(hex_color: str) -> float:
    r, g, b = _hex_to_rgb(hex_color)

    def lin(c: float) -> float:
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def _contrast_ratio(a: str, b: str) -> float:
    la, lb = _relative_luminance(a), _relative_luminance(b)
    lighter, darker = max(la, lb), min(la, lb)
    return (lighter + 0.05) / (darker + 0.05)


def _mix(hex_a: str, hex_b: str, t: float) -> str:
    ra, ga, ba = _hex_to_rgb(hex_a)
    rb, gb, bb = _hex_to_rgb(hex_b)
    return _rgb_to_hex(
        round(ra + (rb - ra) * t),
        round(ga + (gb - ga) * t),
        round(ba + (bb - ba) * t),
    )


def _pick_text_color(bg: str) -> str:
    """Near-black or near-white for best legibility on bg."""
    near_black = "1A1A1A"
    near_white = "FAFAFA"
    return (
        near_black
        if _contrast_ratio(bg, near_black) >= _contrast_ratio(bg, near_white)
        else near_white
    )


# ---------------------------------------------------------------------------
# Inputs and tokens
# ---------------------------------------------------------------------------


class BrandInputs(BaseModel):
    primary: Annotated[str, Field(pattern=r"^[0-9A-Fa-f]{6}$")]
    secondary: Annotated[str, Field(pattern=r"^[0-9A-Fa-f]{6}$")]
    background: Annotated[str, Field(pattern=r"^[0-9A-Fa-f]{6}$")] = "FFFFFF"
    head_family: str = "Inter"
    body_family: str = "Inter"
    logo_path: str | None = None
    personality: Personality = "confident_corporate"

    @field_validator("primary", "secondary", "background", mode="before")
    @classmethod
    def strip_hash(cls, v: str) -> str:
        return v.lstrip("#") if isinstance(v, str) else v


class ColorTokens(BaseModel):
    primary: str
    secondary: str
    background: str
    surface: str
    on_background: str
    on_primary: str
    on_secondary: str
    muted: str
    rule: str
    accent_soft: str


class TypeTokens(BaseModel):
    head_family: str
    body_family: str
    eyebrow: int = 11
    body: int = 16
    body_small: int = 13
    caption: int = 10
    h1: int = 44
    h2: int = 32
    h3: int = 22
    display: int = 120


class SpaceTokens(BaseModel):
    margin: float = 0.6
    gutter: float = 0.4
    block_gap: float = 0.35
    tight_gap: float = 0.15


class MotionTokens(BaseModel):
    intensity: Literal["subtle", "standard", "cinematic"]
    section_transition: str
    content_transition: str


class Theme(BaseModel):
    color: ColorTokens
    type: TypeTokens
    space: SpaceTokens
    motion: MotionTokens
    logo_path: str | None = None
    personality: Personality = "confident_corporate"

    @classmethod
    def from_brand(cls, b: BrandInputs) -> Self:
        bg = b.background
        primary = b.primary
        secondary = b.secondary
        on_bg = _pick_text_color(bg)

        if _relative_luminance(bg) > 0.5:
            surface = _mix(bg, primary, 0.04)
            muted = _mix(on_bg, bg, 0.45)
            rule = _mix(on_bg, bg, 0.85)
            accent_soft = _mix(bg, primary, 0.10)
        else:
            surface = _mix(bg, "FFFFFF", 0.06)
            muted = _mix(on_bg, bg, 0.35)
            rule = _mix(on_bg, bg, 0.75)
            accent_soft = _mix(bg, primary, 0.20)

        color = ColorTokens(
            primary=primary,
            secondary=secondary,
            background=bg,
            surface=surface,
            on_background=on_bg,
            on_primary=_pick_text_color(primary),
            on_secondary=_pick_text_color(secondary),
            muted=muted,
            rule=rule,
            accent_soft=accent_soft,
        )

        motion_table: dict[Personality, MotionTokens] = {
            "calm_editorial": MotionTokens(
                intensity="subtle", section_transition="fade", content_transition="fade"
            ),
            "confident_corporate": MotionTokens(
                intensity="standard", section_transition="morph", content_transition="fade"
            ),
            "energetic_startup": MotionTokens(
                intensity="cinematic",
                section_transition="morph_zoom",
                content_transition="push_left",
            ),
            "bold_editorial": MotionTokens(
                intensity="cinematic",
                section_transition="morph_zoom",
                content_transition="fade",
            ),
        }

        return cls(
            color=color,
            type=TypeTokens(head_family=b.head_family, body_family=b.body_family),
            space=SpaceTokens(),
            motion=motion_table[b.personality],
            logo_path=b.logo_path,
            personality=b.personality,
        )
