"""One error format for every endpoint.

Every error response has the same shape, so the frontend can always show `error.message`:

    {
      "error": {
        "code": "VALIDATION_ERROR",
        "message": "Some fields are missing or invalid.",
        "details": [{"field": "email", "message": "Field required"}]
      }
    }

`code` is a stable, machine-readable name. `message` is safe to show to users.
`details` lists field problems and is empty for other errors.
"""

import logging
from collections.abc import Sequence
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DBAPIError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

logger = logging.getLogger(__name__)

# Parts of a validation error location that say where a value came from, not which field it was.
_LOCATION_SOURCES = {"body", "query", "path", "header", "cookie"}


class AppError(Exception):
    """An expected error, such as a broken business rule, with a message safe to show to users."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        details: list[dict[str, Any]] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details or []
        self.headers = headers


def error_body(code: str, message: str, details: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    return {"error": {"code": code, "message": message, "details": details or []}}


def _field_name(location: Sequence[Any]) -> str:
    """Turn a location such as ("body", "profile", "years_experience") into "profile.years_experience"."""
    parts = [str(part) for part in location if part not in _LOCATION_SOURCES]
    return ".".join(parts) or "request"


async def _app_error(request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code, content=error_body(exc.code, exc.message, exc.details), headers=exc.headers
    )


def _field_message(error: dict[str, Any]) -> str:
    """The message for one field, without pydantic's "Value error, " prefix on the app's own checks (V-08)."""
    return str(error["msg"]).removeprefix("Value error, ")


async def _validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    details = [{"field": _field_name(error["loc"]), "message": _field_message(error)} for error in exc.errors()]
    return JSONResponse(
        status_code=422,
        content=error_body("VALIDATION_ERROR", "Some fields are missing or invalid.", details),
    )


async def _http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    status = HTTPStatus(exc.status_code)
    message = exc.detail if isinstance(exc.detail, str) else status.phrase
    return JSONResponse(
        status_code=exc.status_code,
        content=error_body(getattr(exc, "error_code", status.name), message),
        headers=getattr(exc, "headers", None),
    )


async def _unhandled_error(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=HTTPStatus.INTERNAL_SERVER_ERROR,
        content=error_body("INTERNAL_ERROR", "Something went wrong on our side. Please try again."),
    )


# PostgreSQL stops one of two transactions that lock the same rows in opposite orders (40P01) or that
# can't both be applied (40001). Nothing was saved, so the person can simply try again (V-22).
_RETRYABLE_STATES = {"40P01", "40001"}


async def _database_error(request: Request, exc: DBAPIError) -> JSONResponse:
    if getattr(exc.orig, "sqlstate", None) in _RETRYABLE_STATES:
        return JSONResponse(
            status_code=409,
            content=error_body("TRY_AGAIN", "Someone else changed this at the same moment. Please try again."),
        )
    return await _unhandled_error(request, exc)


INTERNAL_ERROR_BODY = error_body("INTERNAL_ERROR", "Something went wrong on our side. Please try again.")


class CatchUnexpectedErrors:
    """Turns an unexpected crash into the usual JSON 500, inside the CORS layer (V-01).

    Starlette's own last-resort handler sits outside every middleware, so its 500 replies get no CORS
    headers and the browser hides them from the frontend. Catching the error here, just inside CORS,
    lets CORS add its headers, so the frontend can read the "Something went wrong" message.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        started = False

        async def tracking_send(message: Message) -> None:
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
            await send(message)

        try:
            await self.app(scope, receive, tracking_send)
        except Exception:
            if started:  # part of a reply has already gone out; nothing better can be sent now
                raise
            logger.exception("Unhandled error on %s %s", scope.get("method"), scope.get("path"))
            response = JSONResponse(status_code=HTTPStatus.INTERNAL_SERVER_ERROR, content=INTERNAL_ERROR_BODY)
            await response(scope, receive, send)


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, _app_error)
    app.add_exception_handler(RequestValidationError, _validation_error)
    app.add_exception_handler(StarletteHTTPException, _http_error)
    app.add_exception_handler(DBAPIError, _database_error)
    app.add_exception_handler(Exception, _unhandled_error)
