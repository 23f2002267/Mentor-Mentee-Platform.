"""FastAPI application entry point. Run with: uvicorn app.main:app --reload"""

import logging
import time
from contextlib import asynccontextmanager

from alembic import command
from alembic.config import Config
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.openapi import install_error_docs
from app.api.routes import admin, ai, auth, chat, end_requests, files, health, me, mentors, notifications, requests, sessions
from app.core.config import BACKEND_DIR, check_production_settings, get_settings
from app.core.errors import CatchUnexpectedErrors, register_error_handlers
from app.core.request_limits import RequestSizeLimitMiddleware
from app.db.session import SessionLocal
from app.services.users import ensure_admin

request_logger = logging.getLogger("app.requests")

# Every route module, all served under the API prefix (/api).
ROUTERS = [
    health.router,
    auth.router,
    me.router,
    files.router,
    mentors.router,
    requests.router,
    sessions.router,
    end_requests.router,
    chat.router,
    notifications.router,
    admin.router,
    ai.router,
]


def configure_logging(level: str) -> None:
    logging.basicConfig(level=level.upper(), format="%(asctime)s %(levelname)s %(name)s: %(message)s", force=True)


DESCRIPTION = (
    "Backend for the IITM BS Student Mentoring and Career Support Platform "
    "(Team Neural_Space, SE-SEP2026-Team-012). Every error uses the same shape: "
    '`{"error": {"code", "message", "details"}}`.'
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """On every start: create or update the tables, then the first admin if there is none."""
    settings = get_settings()
    if settings.environment != "test":  # the tests build their own database
        command.upgrade(Config(str(BACKEND_DIR / "alembic.ini")), "head")
        configure_logging(settings.log_level)  # alembic.ini replaces the app's log setup
        with SessionLocal() as session:
            if ensure_admin(session, settings.admin_email, settings.admin_password):
                logging.getLogger("app").warning("Created the first admin, %s", settings.admin_email)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    check_production_settings(settings)
    configure_logging(settings.log_level)

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=DESCRIPTION,
        openapi_url=f"{settings.api_prefix}/openapi.json",
        docs_url=f"{settings.api_prefix}/docs",
        redoc_url=None,
        lifespan=lifespan,
    )

    # Both added before CORS, so they run inside it and their 413 and 500 replies carry CORS headers.
    app.add_middleware(RequestSizeLimitMiddleware, max_bytes=settings.max_request_bytes)
    app.add_middleware(CatchUnexpectedErrors)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_origin_regex=r"https://(?:.*\.vercel\.app|[a-z0-9-]+--mentor-mentee-platform\.amplify\.app)",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        started = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - started) * 1000
        request_logger.info("%s %s -> %s (%.0f ms)", request.method, request.url.path, response.status_code, elapsed_ms)
        return response

    register_error_handlers(app)
    for router in ROUTERS:
        app.include_router(router, prefix=settings.api_prefix)
    install_error_docs(app, ROUTERS)
    return app


app = create_app()
