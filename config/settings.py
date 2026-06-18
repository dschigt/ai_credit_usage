"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


PROJECT_NAME = "ai_credit_usage"
ENV_FILE = Path(f"/etc/{PROJECT_NAME}.env")
LOCAL_ENV_FILE = Path(".env")


def load_environment() -> None:
    """Load production environment variables when the file exists."""
    if ENV_FILE.exists():
        load_dotenv(ENV_FILE)
    if LOCAL_ENV_FILE.exists():
        load_dotenv(LOCAL_ENV_FILE, override=False)


@dataclass(frozen=True)
class Settings:
    """Typed settings consumed by Flask and service modules."""

    secret_key: str
    database_host: str
    database_port: int
    database_name: str
    database_user: str
    database_password: str
    session_cookie_secure: bool
    remember_cookie_secure: bool
    demo_mode: bool
    permanent_session_lifetime_days: int

    @classmethod
    def from_env(cls) -> "Settings":
        load_environment()
        return cls(
            secret_key=os.getenv("SECRET_KEY", "dev-only-change-me"),
            database_host=os.getenv("DATABASE_HOST", "localhost"),
            database_port=int(os.getenv("DATABASE_PORT", "3306")),
            database_name=os.getenv("DATABASE_NAME", PROJECT_NAME),
            database_user=os.getenv("DATABASE_USER", "sa-creditspender"),
            database_password=os.getenv("DATABASE_PASSWORD", ""),
            session_cookie_secure=_as_bool(os.getenv("SESSION_COOKIE_SECURE"), True),
            remember_cookie_secure=_as_bool(os.getenv("REMEMBER_COOKIE_SECURE"), True),
            demo_mode=_as_bool(os.getenv("DEMO_MODE"), False),
            permanent_session_lifetime_days=int(os.getenv("PERMANENT_SESSION_LIFETIME_DAYS", "3650")),
        )


def _as_bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}

