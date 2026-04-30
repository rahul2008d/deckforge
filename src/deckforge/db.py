"""Database models — SQLModel (Pydantic + SQLAlchemy).

SQLite for v1. Switch to Postgres by changing DATABASE_URL; SQLModel/SQLAlchemy
handles the rest. We keep the schema flat and obvious because the alternative
(elaborate ORM relationships) costs us more than it saves at this scale.

A Deck stores its SlideIR + theme as JSON columns. PPTX bytes are *not*
stored — they're regenerated on demand from SlideIR + theme. That means
fixing a renderer bug improves every existing deck for free.
"""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel


def _now() -> datetime:
    return datetime.now(UTC)


class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    email: str = Field(index=True, unique=True)
    password_hash: str
    plan: str = Field(default="free")  # "free" | "pro"
    stripe_customer_id: str | None = Field(default=None, index=True)
    decks_generated: int = Field(default=0)
    logo_path: str | None = Field(default=None)
    created_at: datetime = Field(default_factory=_now)


class BrandPreset(SQLModel, table=True):
    """User's saved brand kit — they shouldn't have to retype colors every time."""

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    name: str
    primary: str
    secondary: str
    background: str = "FFFFFF"
    head_family: str = "Calibri"
    body_family: str = "Calibri"
    logo_path: str | None = None
    personality: str = "confident_corporate"
    is_default: bool = False
    created_at: datetime = Field(default_factory=_now)


class Deck(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    title: str
    # Stored as JSON — full SlideIR document
    slide_ir: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    # Stored as JSON — full Theme document at the time of generation
    theme: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    # Source brief the user typed, for regenerating
    source_brief: str = ""
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)


class GenerationLog(SQLModel, table=True):
    """Every generation, logged. Powers usage limits, debugging, and analytics."""

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    deck_id: int | None = Field(default=None, foreign_key="deck.id")
    backend: str  # "deterministic" | "anthropic"
    success: bool
    duration_ms: int
    error: str | None = None
    created_at: datetime = Field(default_factory=_now, index=True)
