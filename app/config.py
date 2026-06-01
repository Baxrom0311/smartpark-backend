"""Application configuration loaded from environment variables.

All settings are read from environment / .env files using pydantic-settings.
Never hardcode secrets here.
"""
from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Strongly-typed application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Database
    database_url: str = Field(
        default="sqlite:///./smartpark.db",
        description="SQLAlchemy connection string. Use postgresql+psycopg2://... in prod.",
    )

    # JWT / Auth
    jwt_secret: str = Field(
        default="dev-secret-change-me",
        description="HMAC secret used to sign JWTs.",
    )
    jwt_alg: str = Field(default="HS256")
    jwt_exp_minutes: int = Field(default=1440, ge=1)

    # Device API
    device_api_key: str = Field(
        default="dev-device-key",
        description="Static key required in X-Device-Key header for ESP32 devices.",
    )

    # Bootstrap admin
    admin_phone: str = Field(default="+998900000000")
    admin_password: str = Field(default="admin123")

    # CORS
    cors_origins: str = Field(
        default="*",
        description="Comma-separated list of allowed origins, or '*'.",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        if self.cors_origins.strip() == "*":
            return ["*"]
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Cached settings accessor."""
    return Settings()
