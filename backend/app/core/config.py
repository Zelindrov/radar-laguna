import json
from functools import lru_cache
from typing import Optional

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

WEAK_SECRET_KEYS = {
    "",
    "dev-secret-key-change-in-production",
    "replace-with-a-strong-random-secret-key",
    "change-me-in-production",
    "changeme",
    "secret",
}


class Settings(BaseSettings):
    app_name: str = "Radar Laguna API"
    environment: str = "development"
    database_url: str = "sqlite:///./radar_laguna_dev.db"
    secret_key: str = "dev-secret-key-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 480
    frontend_origins: str = "http://localhost:5500,http://127.0.0.1:5500"
    initial_admin_email: Optional[str] = None
    initial_admin_password: Optional[str] = None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_production_secret_key(self) -> "Settings":
        if self.environment.strip().lower() == "production":
            key = self.secret_key.strip()
            if key.lower() in WEAK_SECRET_KEYS or len(key) < 32:
                raise ValueError(
                    "SECRET_KEY must be set to a strong random value (at least 32 characters) in production."
                )
        return self

    @property
    def cors_origins_list(self) -> list[str]:
        raw = (self.frontend_origins or "").strip()
        if not raw:
            return []

        items: list[str]
        if raw.startswith("["):
            try:
                parsed = json.loads(raw)
                items = [str(item) for item in parsed] if isinstance(parsed, list) else raw.split(",")
            except Exception:
                items = raw.strip("[]").split(",")
        else:
            items = raw.split(",")

        cleaned: list[str] = []
        for origin in items:
            normalized = origin.strip().strip("\"'").rstrip("/")
            if normalized and normalized not in cleaned:
                cleaned.append(normalized)
        return cleaned

    @property
    def normalized_database_url(self) -> str:
        url = self.database_url.strip()
        if url.startswith("postgres://"):
            return url.replace("postgres://", "postgresql+psycopg://", 1)
        if url.startswith("postgresql://") and "+psycopg" not in url:
            return url.replace("postgresql://", "postgresql+psycopg://", 1)
        return url


@lru_cache
def get_settings() -> Settings:
    return Settings()
