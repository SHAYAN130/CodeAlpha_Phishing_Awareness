from __future__ import annotations

import os
import secrets
import warnings
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

@dataclass(frozen=True)
class Settings:
    app_env: str
    database_url: str | None
    secret_key: str
    frontend_origins: tuple[str, ...]
    cookie_secure: bool
    login_rate_limit: int
    login_rate_window_seconds: int
    ai_provider: str
    ai_api_key: str
    ai_model: str

    @property
    def production(self) -> bool:
        return self.app_env == "production"


def get_settings() -> Settings:
    app_env = os.getenv("APP_ENV", "development").strip().lower()
    database_url = os.getenv("DATABASE_URL")
    secret_key = os.getenv("SECRET_KEY", "")
    cookie_secure = os.getenv("COOKIE_SECURE", "").strip().lower() in {"1", "true", "yes"}
    login_rate_limit = int(os.getenv("LOGIN_RATE_LIMIT", "5"))
    login_rate_window_seconds = int(os.getenv("LOGIN_RATE_WINDOW_SECONDS", "60"))
    ai_provider = os.getenv("AI_PROVIDER", "local").strip().lower()
    ai_api_key = os.getenv("AI_API_KEY", "").strip()
    ai_model = os.getenv("AI_MODEL", "gpt-4o-mini").strip()
    origins = tuple(
        origin.strip().rstrip("/")
        for origin in os.getenv("FRONTEND_ORIGINS", "http://127.0.0.1:5173").split(",")
        if origin.strip()
    )

    if app_env == "production":
        if len(secret_key) < 32:
            raise RuntimeError("SECRET_KEY must be at least 32 characters in production.")
        if not cookie_secure:
            raise RuntimeError("COOKIE_SECURE must be enabled in production.")
        if any(not origin.startswith("https://") for origin in origins):
            raise RuntimeError("Production FRONTEND_ORIGINS must use HTTPS.")
    if app_env not in {"development", "test", "production"}:
        raise RuntimeError("APP_ENV must be development, test, or production.")
    if any(origin == "*" or urlsplit(origin).scheme not in {"http", "https"} or not urlsplit(origin).netloc for origin in origins):
        raise RuntimeError("FRONTEND_ORIGINS must contain exact HTTP or HTTPS origins; wildcards are not allowed.")
    if login_rate_limit < 1 or login_rate_window_seconds < 1:
        raise RuntimeError("Login rate-limit settings must be positive integers.")
    elif not secret_key:
        secret_key = secrets.token_urlsafe(48)
        warnings.warn(
            "SECRET_KEY is unset; development CSRF signatures will change on restart.",
            RuntimeWarning,
            stacklevel=2,
        )

    return Settings(
        app_env=app_env,
        database_url=database_url,
        secret_key=secret_key,
        frontend_origins=origins,
        cookie_secure=cookie_secure,
        login_rate_limit=login_rate_limit,
        login_rate_window_seconds=login_rate_window_seconds,
        ai_provider=ai_provider,
        ai_api_key=ai_api_key,
        ai_model=ai_model,
    )


settings = get_settings()
