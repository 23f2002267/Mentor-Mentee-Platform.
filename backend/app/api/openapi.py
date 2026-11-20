"""Documents every endpoint's error replies in the OpenAPI spec (V-21).

FastAPI only knows its own 422 body, `{"detail": [...]}`. This swaps it for the app's `{"error": ...}` shape
and adds every error an endpoint can return. Errors that follow from an endpoint's dependencies (login,
role, rate limit, request body) are worked out here. Business-rule errors are listed on each route with
`openapi_extra=errors(CODE=status, ...)`; tests/test_openapi.py checks every raised code is listed somewhere.
"""

from collections.abc import Callable, Iterator
from http import HTTPStatus

from fastapi import FastAPI
from fastapi.dependencies.models import Dependant
from fastapi.routing import APIRoute, APIRouter

from app.api.deps import get_current_user, get_verified_user
from app.core.config import get_settings
from app.schemas.common import ErrorOut

_KEY = "x-error-codes"
_SCHEMA_REF = {"$ref": "#/components/schemas/ErrorOut"}


def errors(**codes: int) -> dict:
    """The business-rule errors a route returns, as CODE=status, e.g. `errors(NOT_FOUND=404)`."""
    return {_KEY: codes}


def _calls(dependant: Dependant) -> Iterator[Callable]:
    for dependency in dependant.dependencies:
        yield dependency.call
        yield from _calls(dependency)


def _codes(route: APIRoute, operation: dict) -> dict[int, list[str]]:
    found: dict[int, list[str]] = {}

    def add(status: int, *codes: str) -> None:
        listed = found.setdefault(status, [])
        listed.extend(code for code in codes if code not in listed)

    calls = set(_calls(route.dependant))
    names = {getattr(call, "__qualname__", "") for call in calls}
    if get_current_user in calls:
        add(401, "NOT_AUTHENTICATED", "INVALID_TOKEN", "TOKEN_EXPIRED")
        add(403, "ACCOUNT_RESTRICTED", "EMAIL_NOT_VERIFIED")
    if get_verified_user in calls:
        add(403, "ACCOUNT_NOT_VERIFIED")
    if any(name.startswith(("require_role.", "require_verified_role.")) for name in names):
        add(403, "FORBIDDEN")
    if any(name.startswith("limit.") for name in names):
        add(429, "RATE_LIMITED")
    if route.body_field is not None:
        add(413, "REQUEST_TOO_LARGE")
    if "422" in operation["responses"]:  # FastAPI adds it to every endpoint that takes input
        add(422, "VALIDATION_ERROR")
    for code, status in operation.pop(_KEY, {}).items():
        add(status, code)
    add(500, "INTERNAL_ERROR")
    return found


def _add_error_responses(spec: dict, routers: list[APIRouter]) -> None:
    prefix = get_settings().api_prefix
    # The route modules' own routers: the app's copies sit inside FastAPI's private include wrappers.
    for route in (route for router in routers for route in router.routes):
        if not isinstance(route, APIRoute) or not route.include_in_schema:
            continue
        for method in route.methods:
            operation = spec["paths"][prefix + route.path_format][method.lower()]
            for status, codes in sorted(_codes(route, operation).items()):
                operation["responses"][str(status)] = {
                    "description": f"{HTTPStatus(status).phrase}. Codes: {', '.join(f'`{c}`' for c in codes)}.",
                    "content": {"application/json": {"schema": _SCHEMA_REF}},
                }
            operation["responses"] = dict(sorted(operation["responses"].items()))
    schemas = spec.setdefault("components", {}).setdefault("schemas", {})
    for unused in ("HTTPValidationError", "ValidationError"):
        schemas.pop(unused, None)
    error_schema = ErrorOut.model_json_schema(ref_template="#/components/schemas/{model}")
    schemas.update(error_schema.pop("$defs"))
    schemas["ErrorOut"] = error_schema
    spec["components"]["schemas"] = dict(sorted(schemas.items()))


def install_error_docs(app: FastAPI, routers: list[APIRouter]) -> None:
    build = app.openapi

    def openapi() -> dict:
        if app.openapi_schema is None:
            _add_error_responses(build(), routers)
        return app.openapi_schema

    app.openapi = openapi
