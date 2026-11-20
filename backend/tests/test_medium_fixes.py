"""Checks for the medium-severity review findings that were fixed (V-03, V-11, V-12).

V-02, V-04 and V-13 need PostgreSQL and are covered in tests/test_accounts_db.py and tests/test_matching_db.py.
"""

import pytest

from app.core import rate_limit
from app.core.errors import AppError
from app.core.rate_limit import RateLimiter, limiter
from app.schemas.matching import MenteeCardProfile
from app.services import accounts

ORIGIN = {"Origin": "http://localhost:5173"}


# ---------- V-03: request size limit ----------

def test_v03_a_declared_oversized_request_is_refused_before_reading(client):
    response = client.post(
        "/api/auth/login", content=b"x" * (7 * 1024 * 1024), headers={"Content-Type": "application/json", **ORIGIN}
    )

    assert response.status_code == 413
    assert response.json()["error"]["code"] == "REQUEST_TOO_LARGE"
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"  # readable by the frontend


def test_v03_a_streamed_oversized_request_is_stopped_part_way(client):
    def chunks():
        for _ in range(8):
            yield b"x" * (1024 * 1024)

    response = client.post("/api/auth/login", content=chunks(), headers={"Content-Type": "application/json", **ORIGIN})

    assert response.status_code == 413
    assert response.json()["error"]["code"] == "REQUEST_TOO_LARGE"
    assert "access-control-allow-origin" in response.headers


def test_v03_normal_requests_are_unaffected(client):
    assert client.post("/api/auth/login", json={"email": "bad", "password": "x"}).status_code == 422


# ---------- V-11: rate limits ----------

class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture
def clock(monkeypatch):
    fake = Clock()
    monkeypatch.setattr(rate_limit.time, "monotonic", fake)
    return fake


def test_v11_the_limiter_counts_within_a_sliding_window(clock):
    counter = RateLimiter()
    assert [counter.hit("k", 3, 60) for _ in range(3)] == [0, 0, 0]
    assert counter.hit("k", 3, 60) == 61  # wait until the oldest event leaves the window

    clock.now += 30
    assert counter.hit("k", 3, 60) == 31
    clock.now += 31
    assert counter.hit("k", 3, 60) == 0  # the first event has left the window
    assert counter.hit("other", 3, 60) == 0  # keys are counted separately


def test_v11_wait_time_records_nothing(clock):
    counter = RateLimiter()
    for _ in range(5):
        assert counter.wait_time("k", 5, 60) == 0
    counter.record("k")
    assert counter.wait_time("k", 1, 60) == 61
    counter.clear("k")
    assert counter.wait_time("k", 1, 60) == 0


def test_v11_each_address_gets_20_login_attempts_a_minute(client):
    statuses = [client.post("/api/auth/login", json={"email": "bad", "password": "x"}).status_code for _ in range(20)]
    response = client.post("/api/auth/login", json={"email": "bad", "password": "x"})

    assert set(statuses) == {422}  # invalid requests count too, so junk can't be used to probe around the limit
    assert response.status_code == 429
    assert response.json()["error"]["code"] == "RATE_LIMITED"
    assert int(response.headers["retry-after"]) > 0


@pytest.mark.parametrize(
    ("path", "allowed"),
    [("/api/auth/otp/resend", 10), ("/api/auth/register/mentor/send-otp", 10)],
)
def test_v11_code_endpoints_are_limited(client, path, allowed):
    for _ in range(allowed):
        client.post(path, json={"email": "not-an-email"})

    assert client.post(path, json={"email": "not-an-email"}).status_code == 429


class EmptySession:
    """A database session with no users in it."""

    def scalar(self, statement):
        return None


def test_v11_an_account_locks_after_5_failed_logins(clock):
    for _ in range(5):
        with pytest.raises(AppError) as error:
            accounts.authenticate(EmptySession(), "victim@ds.study.iitm.ac.in", "wrong")
        assert error.value.code == "INVALID_CREDENTIALS"

    with pytest.raises(AppError) as error:
        accounts.authenticate(EmptySession(), "Victim@ds.study.iitm.ac.in", "wrong")  # any letter case
    assert error.value.code == "RATE_LIMITED"
    assert "failed logins for this account" in error.value.message

    clock.now += 15 * 60 + 1  # after 15 minutes the account can be tried again
    with pytest.raises(AppError) as error:
        accounts.authenticate(EmptySession(), "victim@ds.study.iitm.ac.in", "wrong")
    assert error.value.code == "INVALID_CREDENTIALS"


def test_v11_limits_can_be_switched_off(client, monkeypatch):
    from app.core.config import get_settings

    monkeypatch.setattr(get_settings(), "rate_limit_enabled", False)
    statuses = {client.post("/api/auth/login", json={"email": "bad", "password": "x"}).status_code for _ in range(25)}

    assert statuses == {422}
    assert not limiter._events


# ---------- V-12: no roll number before a match ----------

def test_v12_the_pre_match_mentee_card_has_no_roll_number():
    assert "roll_number" not in MenteeCardProfile.model_fields
