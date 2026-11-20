"""Every kind of error comes back in the same shape: {"error": {"code", "message", "details"}}."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel
from sqlalchemy.exc import OperationalError

from app.core.errors import AppError
from app.main import create_app


class Profile(BaseModel):
    years_experience: int


class Payload(BaseModel):
    email: str
    profile: Profile


class DatabaseFailure(Exception):
    def __init__(self, sqlstate: str) -> None:
        super().__init__(sqlstate)
        self.sqlstate = sqlstate


@pytest.fixture
def error_app() -> FastAPI:
    """The real app plus a few routes that fail on purpose."""
    app = create_app()

    @app.post("/test/echo")
    def echo(payload: Payload) -> Payload:
        return payload

    @app.get("/test/rule-broken")
    def rule_broken():
        raise AppError(409, "MENTOR_AT_CAPACITY", "This mentor has no free slots.")

    @app.get("/test/crash")
    def crash():
        raise RuntimeError("boom")

    @app.get("/test/database/{state}")
    def database_error(state: str):
        raise OperationalError("UPDATE ...", {}, DatabaseFailure(state))

    return app


def test_validation_error_lists_each_field(error_app):
    client = TestClient(error_app)

    response = client.post("/test/echo", json={"profile": {"years_experience": "many"}})

    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["message"] == "Some fields are missing or invalid."
    assert {item["field"] for item in error["details"]} == {"email", "profile.years_experience"}


def test_app_error_keeps_its_status_code_and_message(error_app):
    client = TestClient(error_app)

    response = client.get("/test/rule-broken")

    assert response.status_code == 409
    assert response.json() == {
        "error": {"code": "MENTOR_AT_CAPACITY", "message": "This mentor has no free slots.", "details": []}
    }


def test_unknown_route_is_not_found(client):
    response = client.get("/api/does-not-exist")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_wrong_method_is_rejected(client):
    response = client.post("/api/health")

    assert response.status_code == 405
    assert response.json()["error"]["code"] == "METHOD_NOT_ALLOWED"


def test_unexpected_crash_hides_the_details(error_app):
    client = TestClient(error_app, raise_server_exceptions=False)

    response = client.get("/test/crash")

    assert response.status_code == 500
    assert response.json() == {
        "error": {
            "code": "INTERNAL_ERROR",
            "message": "Something went wrong on our side. Please try again.",
            "details": [],
        }
    }


def test_an_unexpected_crash_is_readable_by_the_frontend(error_app):
    """V-01: the 500 reply carries CORS headers, so the browser lets the frontend read the message."""
    client = TestClient(error_app, raise_server_exceptions=False)

    response = client.get("/test/crash", headers={"Origin": "http://localhost:5173"})

    assert response.status_code == 500
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert response.json()["error"]["code"] == "INTERNAL_ERROR"


def test_a_crash_is_still_logged(error_app, caplog):
    TestClient(error_app, raise_server_exceptions=False).get("/test/crash")

    assert "Unhandled error on GET /test/crash" in caplog.text
    assert "RuntimeError: boom" in caplog.text


@pytest.mark.parametrize("state", ["40P01", "40001"])
def test_v22_a_deadlock_asks_the_person_to_try_again(error_app, state):
    response = TestClient(error_app).get(f"/test/database/{state}")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "TRY_AGAIN"


def test_other_database_errors_are_still_a_500(error_app):
    response = TestClient(error_app, raise_server_exceptions=False).get("/test/database/08006")

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "INTERNAL_ERROR"
