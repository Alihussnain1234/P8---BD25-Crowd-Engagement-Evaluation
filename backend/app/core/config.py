from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "BD25 Crowd Insights API"
    app_version: str = "0.1.0"
    app_env: str = Field(default="development", validation_alias="APP_ENV")
    log_level: str = Field(default="INFO", validation_alias="LOG_LEVEL")
    secret_key: str = Field(
        default="change-me-for-local-development", validation_alias="SECRET_KEY"
    )
    database_url: str = Field(
        default="sqlite+pysqlite:///./bd25_local.db",
        validation_alias="DATABASE_URL",
    )
    api_cors_origins: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173",
        validation_alias="API_CORS_ORIGINS",
    )
    seed_demo_accounts: bool = Field(default=False, validation_alias="SEED_DEMO_ACCOUNTS")
    demo_admin_email: str | None = Field(default=None, validation_alias="DEMO_ADMIN_EMAIL")
    demo_admin_password: str | None = Field(default=None, validation_alias="DEMO_ADMIN_PASSWORD")
    demo_analyst_email: str | None = Field(default=None, validation_alias="DEMO_ANALYST_EMAIL")
    demo_analyst_password: str | None = Field(
        default=None, validation_alias="DEMO_ANALYST_PASSWORD"
    )
    demo_viewer_email: str | None = Field(default=None, validation_alias="DEMO_VIEWER_EMAIL")
    demo_viewer_password: str | None = Field(default=None, validation_alias="DEMO_VIEWER_PASSWORD")
    auth_session_cookie_name: str = Field(
        default="bd25_session",
        validation_alias="AUTH_SESSION_COOKIE_NAME",
    )
    auth_session_minutes: int = Field(default=480, validation_alias="AUTH_SESSION_MINUTES")
    auth_cookie_secure: bool = Field(default=False, validation_alias="AUTH_COOKIE_SECURE")
    login_rate_limit_attempts: int = Field(default=5, validation_alias="LOGIN_RATE_LIMIT_ATTEMPTS")
    login_rate_limit_window_seconds: int = Field(
        default=900,
        validation_alias="LOGIN_RATE_LIMIT_WINDOW_SECONDS",
    )
    csv_upload_max_bytes: int = Field(default=5_000_000, validation_alias="CSV_UPLOAD_MAX_BYTES")

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.api_cors_origins.split(",") if origin.strip()]

    @property
    def is_development(self) -> bool:
        return self.app_env.lower() in {"dev", "development", "local", "test"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
