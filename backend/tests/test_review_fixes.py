"""Regression checks for the code-review findings that were fixed (V-03 to V-12, V-15, V-20).

The other fixes need PostgreSQL and are covered in tests/test_accounts_db.py and tests/test_matching_db.py (V-02,
V-04, V-13, V-18); the locking fixes (V-16, V-17, V-22) can only be shown by reading the code.
"""

import uuid
from types import SimpleNamespace

import pytest
from sqlalchemy.exc import IntegrityError

from app.core import rate_limit
from app.core.config import BACKEND_DIR, Settings, get_settings
from app.core.errors import AppError
from app.core.rate_limit import RateLimiter, limiter
from app.models import (
    MenteeProfile,
    MentorProfile,
    User,
    VerificationDocument,
)
from app.models.enums import AcademicLevel, AccountStatus, Industry, UserRole
from app.schemas.matching import MenteeCardProfile
from app.services import accounts
from app.services import email as email_service
from app.services.accounts import registration_conflict
from app.services.admin_accounts import search_text
from app.services.email import Email, send_email
from app.services.profiles import MAX_DOCUMENTS_PER_ACCOUNT, add_document
from tests.test_migrations import offline_sql

PDF = b"%PDF-1.4\nid"
ORIGIN = {"Origin": "http://localhost:5173"}


def test_v05_a_blank_roll_number_is_refused(client):
    response = client.post(
        "/api/auth/register/mentee",
        data={
            "email": "23f1000999@ds.study.iitm.ac.in", "full_name": "Test", "roll_number": "   ",
            "password": "long-enough", "academic_level": "BS_DEGREE", "primary": "JOB_CAREER", "secondary": "Tech / AI",
        },
        files={"document": ("id.pdf", PDF, "application/pdf")},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "ROLL_NUMBER_REQUIRED"


def test_v06_settings_always_read_the_backend_env_file():
    assert Settings.model_config["env_file"] == BACKEND_DIR / ".env"


def integrity_error(constraint: str | None) -> IntegrityError:
    original = Exception("duplicate key")
    original.diag = SimpleNamespace(constraint_name=constraint)
    return IntegrityError("INSERT ...", {}, original)


def test_v07_racing_sign_ups_get_a_clear_conflict():
    email = registration_conflict(integrity_error("uq_users_email"))
    roll = registration_conflict(integrity_error("uq_mentee_profiles_roll_number"))

    assert (email.status_code, email.code) == (409, "EMAIL_TAKEN")
    assert (roll.status_code, roll.code) == (409, "ROLL_NUMBER_TAKEN")
    assert registration_conflict(integrity_error("some_other_constraint")) is None
    assert registration_conflict(ValueError("not a database error")) is None


def test_v08_field_messages_have_no_value_error_prefix(client):
    response = client.post("/api/auth/login", json={"email": "not-an-email", "password": "x"})

    assert response.json()["error"]["details"][0]["message"] == "Enter a valid email address."


def test_v09_smtp_can_use_tls_from_the_start(monkeypatch):
    settings = get_settings()
    calls = []

    class FakeSSL:
        def __init__(self, host, port, timeout):
            calls.append(("ssl", port))

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def starttls(self):
            calls.append(("starttls",))

        def login(self, username, password):
            pass

        def send_message(self, message):
            calls.append(("send",))

    monkeypatch.setattr(settings, "email_backend", "smtp")
    monkeypatch.setattr(settings, "smtp_ssl", True)
    monkeypatch.setattr(settings, "smtp_port", 465)
    monkeypatch.setattr(email_service.smtplib, "SMTP_SSL", FakeSSL)

    send_email(Email(to="a@b.co", subject="Hi", body="Body"))

    assert calls == [("ssl", 465), ("send",)]  # no STARTTLS on a connection that's already encrypted


def test_v10_user_emails_are_stored_lowercase():
    assert User(email="Admin@Study.IITM.ac.in").email == "admin@study.iitm.ac.in"
    assert "CONSTRAINT ck_users_email_lowercase CHECK (email = lower(email))" in offline_sql("upgrade", "head")


def test_v15_an_account_holds_at_most_ten_documents(tmp_path):
    user = User(id=uuid.uuid4(), role=UserRole.MENTEE, status=AccountStatus.REJECTED)  # the only status that uploads
    user.documents = [VerificationDocument() for _ in range(MAX_DOCUMENTS_PER_ACCOUNT)]

    with pytest.raises(AppError) as error:
        add_document(None, None, user, PDF, "id.pdf", None)

    assert error.value.code == "TOO_MANY_DOCUMENTS"


def test_v20_mentee_search_includes_the_academic_level():
    mentee = User(full_name="Priya Sharma", email="21f1000123@ds.study.iitm.ac.in", role=UserRole.MENTEE)
    mentee.mentee_profile = MenteeProfile(roll_number="21f1000123", academic_level=AcademicLevel.BSC_DEGREE)
    mentor = User(full_name="Rahul Verma", email="rahul.v@alumni.iitm.ac.in", role=UserRole.MENTOR)
    mentor.mentor_profile = MentorProfile(current_position="Data Scientist, Acme", industry=Industry.DATA_SCIENCE)

    assert "BSc Degree" in search_text(mentee)
    assert "21f1000123" in search_text(mentee)
    assert "Data Science" in search_text(mentor) and "Data Scientist, Acme" in search_text(mentor)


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
