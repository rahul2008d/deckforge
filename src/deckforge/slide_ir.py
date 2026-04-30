"""SlideIR — typed slide schema, the contract between AI and rendering.

Archetypes chosen for the target user (non-PowerPoint people making real decks
for real audiences): title, agenda, section divider, bullets, single stat,
comparison, quote, image with caption, closing. These nine cover ~90% of decks
a teacher, small business owner, or freelancer actually makes.

AI output is validated against these models at the boundary. Anything that
doesn't validate gets one retry with the validation error fed back, then we
fail loudly. We never let unvalidated model output reach the renderer.
"""

from typing import Annotated, Literal

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Shared value objects
# ---------------------------------------------------------------------------


class Attribution(BaseModel):
    text: str
    url: str | None = None


class ImageRef(BaseModel):
    """Reference to an asset. Path is local during dev; in prod this is an
    object-storage key resolved by the asset service."""

    path: str
    alt: str = ""


# ---------------------------------------------------------------------------
# Slide archetypes — v1 set of 9
# ---------------------------------------------------------------------------


class TitleSlide(BaseModel):
    kind: Literal["title"] = "title"
    headline: Annotated[str, Field(min_length=1, max_length=120)]
    subtitle: str | None = Field(default=None, max_length=200)
    eyebrow: str | None = Field(default=None, max_length=40)
    presenter: str | None = Field(default=None, max_length=80)


class AgendaItem(BaseModel):
    title: Annotated[str, Field(min_length=1, max_length=60)]
    detail: str | None = Field(default=None, max_length=120)


class AgendaSlide:
    """Numbered or bulleted list of what's coming. Different from BulletsSlide
    because it has explicit ordinal treatment."""

    pass


class AgendaSlideModel(BaseModel):
    kind: Literal["agenda"] = "agenda"
    headline: Annotated[str, Field(min_length=1, max_length=80)] = "Agenda"
    items: Annotated[list[AgendaItem], Field(min_length=2, max_length=7)]


class SectionDividerSlide(BaseModel):
    """Section break. Big number + section title. Earns the cinematic motion."""

    kind: Literal["section"] = "section"
    number: Annotated[str, Field(max_length=4)]  # "01", "02", "I", "II"
    title: Annotated[str, Field(min_length=1, max_length=80)]
    blurb: str | None = Field(default=None, max_length=200)


class BulletsSlide(BaseModel):
    """A focused list. We cap at 6 bullets — more than that and you should
    split the slide. The renderer enforces this; the AI prompt suggests it."""

    kind: Literal["bullets"] = "bullets"
    headline: Annotated[str, Field(min_length=1, max_length=100)]
    bullets: Annotated[list[str], Field(min_length=1, max_length=6)]
    supporting: str | None = Field(default=None, max_length=200)


class SingleStatSlide(BaseModel):
    kind: Literal["single_stat"] = "single_stat"
    value: Annotated[str, Field(min_length=1, max_length=12)]
    label: Annotated[str, Field(min_length=1, max_length=80)]
    supporting: str | None = Field(default=None, max_length=400)
    attribution: Attribution | None = None


class ComparisonItem(BaseModel):
    title: Annotated[str, Field(min_length=1, max_length=60)]
    points: Annotated[list[str], Field(min_length=1, max_length=5)]
    accent: bool = False


class ComparisonSlide(BaseModel):
    kind: Literal["comparison"] = "comparison"
    headline: Annotated[str, Field(min_length=1, max_length=120)]
    left: ComparisonItem
    right: ComparisonItem
    takeaway: str | None = Field(default=None, max_length=160)


class QuoteSlide(BaseModel):
    """Pull quote with attribution. Looks great, hard to mess up."""

    kind: Literal["quote"] = "quote"
    quote: Annotated[str, Field(min_length=1, max_length=400)]
    attribution: Annotated[str, Field(min_length=1, max_length=80)]
    role: str | None = Field(default=None, max_length=80)


class ImageCaptionSlide(BaseModel):
    """Half-bleed image with text on the other side."""

    kind: Literal["image_caption"] = "image_caption"
    image: ImageRef
    headline: Annotated[str, Field(min_length=1, max_length=80)]
    body: Annotated[str, Field(min_length=1, max_length=400)]
    image_side: Literal["left", "right"] = "right"


class ClosingSlide(BaseModel):
    kind: Literal["closing"] = "closing"
    headline: str = "Thank you"
    cta: str | None = Field(default=None, max_length=160)
    contact: str | None = Field(default=None, max_length=80)

class Milestone(BaseModel):
    label: Annotated[str, Field(min_length=1, max_length=40)]
    date: Annotated[str, Field(min_length=1, max_length=20)]
    detail: str | None = Field(default=None, max_length=80)


class TimelineSlide(BaseModel):
    kind: Literal["timeline"] = "timeline"
    headline: Annotated[str, Field(min_length=1, max_length=100)]
    milestones: Annotated[list[Milestone], Field(min_length=2, max_length=5)]


class Metric(BaseModel):
    value: Annotated[str, Field(min_length=1, max_length=10)]
    label: Annotated[str, Field(min_length=1, max_length=40)]
    change: str | None = Field(default=None, max_length=20)
    trend: Literal["up", "down"] | None = None


class MetricsGridSlide(BaseModel):
    kind: Literal["metrics_grid"] = "metrics_grid"
    headline: Annotated[str, Field(min_length=1, max_length=100)]
    metrics: Annotated[list[Metric], Field(min_length=3, max_length=4)]
    supporting: str | None = Field(default=None, max_length=200)

# Discriminated union — Pydantic dispatches on `kind` for parsing
type Slide = (
    TitleSlide
    | AgendaSlideModel
    | SectionDividerSlide
    | BulletsSlide
    | SingleStatSlide
    | ComparisonSlide
    | QuoteSlide
    | ImageCaptionSlide
    | ClosingSlide
    | TimelineSlide          
    | MetricsGridSlide 
)


# ---------------------------------------------------------------------------
# Deck
# ---------------------------------------------------------------------------


class DeckMeta(BaseModel):
    title: Annotated[str, Field(min_length=1, max_length=120)]
    author: str | None = Field(default=None, max_length=80)
    purpose: Literal[
        "general", "sales_pitch", "investor_pitch", "all_hands",
        "lecture", "training", "report",
    ] = "general"


class Deck(BaseModel):
    """A deck is metadata + an ordered list of typed slides.

    The discriminator `kind` lets Pydantic parse a JSON list of slides into
    the right model class. This is how we validate AI output:

        deck = Deck.model_validate_json(ai_output_string)
    """

    meta: DeckMeta
    slides: Annotated[
        list[
            Annotated[
                Slide,
                Field(discriminator="kind"),
            ]
        ],
        Field(min_length=1, max_length=40),
    ]
