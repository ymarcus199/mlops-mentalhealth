"""Application configuration loaded from environment variables."""

from __future__ import annotations

import functools
import secrets
import warnings

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with env-based configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ── Environment ──────────────────────────────────────────────────
    environment: str = "development"
    log_level: str = "INFO"
    backend_port: int = 8000

    # ── Database ─────────────────────────────────────────────────────
    database_url: str = "sqlite+aiosqlite:///./mann_saathi.db"

    # ── Security ─────────────────────────────────────────────────────
    jwt_secret: str = ""
    jwt_algorithm: str = "HS256"
    jwt_expiry_hours: int = 12
    encryption_key: str = ""

    # ── CORS ─────────────────────────────────────────────────────────
    cors_origins: str = "http://localhost:5173"

    # ── Rate Limiting ────────────────────────────────────────────────
    rate_limit_chat: str = "30/minute"
    rate_limit_auth: str = "10/minute"

    # ── Gemini (Phase 2+) ────────────────────────────────────────────
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    # ── Configurable Dataset & Model Paths ───────────────────────────
    sahaay_train_path: str = "backend/data/sahaay_train.csv"
    sahaay_val_path: str = "backend/data/sahaay_val.csv"
    sahaay_test_path: str = "backend/data/sahaay_hf_test_clean.csv"
    sahaay_model_output_dir: str = "backend/models/muril_calibrated_v2"

    # ── Hospital Finder (Phase 4) ────────────────────────────────────
    overpass_timeout: int = 10
    hospital_cache_ttl: int = 600

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    def validate_security(self) -> None:
        """Validate and auto-generate security keys in dev mode."""
        if not self.jwt_secret:
            if self.is_production:
                raise ValueError("JWT_SECRET must be set in production.")
            self.jwt_secret = secrets.token_hex(32)
            warnings.warn(
                "JWT_SECRET not set. Auto-generated for development. "
                "Set JWT_SECRET in .env for production.",
                UserWarning,
                stacklevel=2,
            )

        if not self.encryption_key:
            if self.is_production:
                raise ValueError("ENCRYPTION_KEY must be set in production.")
            from cryptography.fernet import Fernet

            self.encryption_key = Fernet.generate_key().decode()
            warnings.warn(
                "ENCRYPTION_KEY not set. Auto-generated for development. "
                "Set ENCRYPTION_KEY in .env for production.",
                UserWarning,
                stacklevel=2,
            )


@functools.lru_cache
def get_settings() -> Settings:
    """Create and validate application settings (cached singleton)."""
    settings = Settings()
    settings.validate_security()
    return settings
