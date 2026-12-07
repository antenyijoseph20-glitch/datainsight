from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration for the DataInsight backend."""

    app_name: str = "DataInsight API"
    app_version: str = "0.1.0"

    environment: Literal["development", "testing", "production"] = "development"
    debug: bool = False

    api_v1_prefix: str = "/api/v1"

    frontend_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:5173"]
    )

    database_url: SecretStr | None = None

    supabase_url: str | None = None
    supabase_anon_key: SecretStr | None = None
    supabase_storage_bucket: str = Field(
        default="datainsight-datasets",
        min_length=1,
        max_length=100,
    )

    max_upload_size_mb: int = Field(default=50, ge=1, le=500)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""

    return Settings()