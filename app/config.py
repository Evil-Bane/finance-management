"""
Application configuration using pydantic-settings.
All values are loaded from environment variables or .env file.
"""

from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration for the Finance Management API."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # ── MongoDB ──────────────────────────────────────────────
    MONGODB_URL: str = "mongodb://localhost:27017"
    DATABASE_NAME: str = "finance_db"

    # ── JWT ──────────────────────────────────────────────────
    JWT_SECRET_KEY: str = "change-this-in-production-please"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # ── Security ─────────────────────────────────────────────
    MAX_LOGIN_ATTEMPTS: int = 5
    LOCKOUT_DURATION_MINUTES: int = 15
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:8000"]

    # ── Rate Limiting ────────────────────────────────────────
    RATE_LIMIT_AUTH: str = "5/minute"

    # ── App ──────────────────────────────────────────────────
    APP_ENV: str = "development"
    DEBUG: bool = True


settings = Settings()
