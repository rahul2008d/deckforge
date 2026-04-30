"""Application settings loaded from environment variables."""

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # Core
    app_name: str = "Deckforge"
    debug: bool = False
    secret_key: str = Field(
        default="dev-only-change-me-in-production-please-32-bytes-min",
        min_length=32,
    )

    # Storage — logos live under storage_dir / "logos" / <user_id> /
    database_url: str = "sqlite+aiosqlite:///./data/deckforge.db"
    storage_dir: Path = Path("./storage")

    # AI
    anthropic_api_key: str | None = None

    # Stripe
    stripe_secret_key: str | None = None
    stripe_webhook_secret: str | None = None
    stripe_price_id_pro_monthly: str | None = None  # price_xxx
    stripe_price_id_pro_yearly: str | None = None

    # Limits
    free_decks_per_month: int = 3
    pro_decks_per_month: int = 200

    # URLs
    base_url: str = "http://localhost:8000"


def get_settings() -> Settings:
    return Settings()
