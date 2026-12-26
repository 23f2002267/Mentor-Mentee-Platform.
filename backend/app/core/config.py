"""Application settings, read from environment variables and the .env file."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent.parent

# Development-only defaults. The app refuses to start in production while they are still in use.
DEV_SECRET_KEY = "dev-only-secret-key-change-me"
DEV_ADMIN_PASSWORD = "admin-password"


class Settings(BaseSettings):
    # Always the backend folder's .env, wherever the app is started from (V-06).
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Mentoring Platform API"
    app_version: str = "0.1.0"
    environment: Literal["development", "test", "production"] = "development"
    api_prefix: str = "/api"
    log_level: str = "INFO"

    # PostgreSQL through the psycopg 3 driver.
    database_url: str = "postgresql+psycopg://mentoring:mentoring@localhost:5432/mentoring"

    # A separate database for the tests that need PostgreSQL. Without it, those tests are skipped.
    test_database_url: str | None = None

    # Browser origins allowed to call the API. The Vite dev server runs on port 5173.
    cors_origins: list[str] = ["http://localhost:5173"]

    # Redis, for the Celery worker that runs the scheduled jobs (app/worker.py). The API itself doesn't need it.
    redis_url: str = "redis://localhost:6379/0"

    # AI Pipe uses the OpenAI-compatible chat completion API.
    aipipe_token: str = ""
    aipipe_base_url: str = "https://aipipe.org/openai/v1"
    aipipe_model: str = "gpt-5.4-nano"
    ai_timeout_seconds: float = 15

    # Signs login tokens and file download links. Must be a long random value in production.
    secret_key: str = DEV_SECRET_KEY
    access_token_hours: int = 12
    remember_me_days: int = 7

    # The first admin, created on startup when the database has no admin. Ignored once any admin exists.
    admin_email: str = "admin@example.com"
    admin_password: str = DEV_ADMIN_PASSWORD

    # Email codes (OTP).
    otp_valid_minutes: int = 10
    otp_max_attempts: int = 5
    otp_resend_seconds: int = 30  # matches the frontend's "Resend OTP in 00:30" countdown

    # Only students with this email domain can register as mentees.
    mentee_email_domain: str = "ds.study.iitm.ac.in"

    # Email delivery. "console" logs each email and saves it to email_outbox_dir (development only).
    email_backend: Literal["console", "smtp"] = "console"
    email_from: str = "IITM BS Mentoring <no-reply@study.iitm.ac.in>"
    email_outbox_dir: Path = BACKEND_DIR / "outbox"
    smtp_host: str = "localhost"
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_starttls: bool = True  # upgrade a plain connection, usually on port 587
    smtp_ssl: bool = False  # connect over TLS from the start, usually on port 465 (V-09)

    # Uploaded documents and profile photos.
    storage_dir: Path = BACKEND_DIR / "uploads"
    # The largest request accepted: a 5 MB document plus the form around it (V-03).
    max_request_bytes: int = 6 * 1024 * 1024

    # Limits on how often login, sign-up and code requests can be tried (V-11).
    rate_limit_enabled: bool = True

    # How long an admin's link to open a verification document stays valid.
    document_link_minutes: int = 5


@lru_cache
def get_settings() -> Settings:
    return Settings()


def check_production_settings(settings: Settings) -> None:
    """Stop the app from starting in production with development-only settings."""
    if settings.environment != "production":
        return
    problems = []
    if settings.secret_key == DEV_SECRET_KEY or len(settings.secret_key) < 32:
        problems.append("SECRET_KEY must be set to a random value of at least 32 characters")
    if settings.admin_password == DEV_ADMIN_PASSWORD:
        problems.append("ADMIN_PASSWORD must be changed from the development default")
    if settings.email_backend == "console":
        problems.append("EMAIL_BACKEND must be smtp, because the console backend only logs emails")
    if problems:
        raise RuntimeError("Unsafe production settings: " + "; ".join(problems))
