"""Checks for the low-severity review findings that were fixed (V-05 to V-10, V-15, V-20).

The rest of the fixes (V-16 and V-17 locking, V-18 and V-19) need PostgreSQL; V-18 is covered in
tests/test_accounts_db.py, and the locking fixes can only be shown by reading the code.
"""

import uuid
from types import SimpleNamespace

import pytest
from sqlalchemy.exc import IntegrityError

from app.core.config import BACKEND_DIR, Settings, get_settings
from app.core.errors import AppError
from app.models import AlumniInvite, MenteeProfile, MentorProfile, User, VerificationDocument
from app.models.enums import AcademicLevel, Industry, UserRole
from app.services import email as email_service
from app.services.accounts import registration_conflict
from app.services.admin_accounts import search_text
from app.services.email import Email, send_email
from app.services.profiles import MAX_DOCUMENTS_PER_ACCOUNT, add_document
from tests.test_migrations import offline_sql

PDF = b"%PDF-1.4\nid"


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


def test_v10_invite_and_user_emails_are_stored_lowercase():
    assert AlumniInvite(email="  Neha.Menon@Alumni.IITM.ac.in ").email == "neha.menon@alumni.iitm.ac.in"
    assert User(email="Admin@Study.IITM.ac.in").email == "admin@study.iitm.ac.in"
    assert "CONSTRAINT ck_alumni_invites_email_lowercase CHECK (email = lower(email))" in offline_sql("upgrade", "head")


def test_v15_an_account_holds_at_most_ten_documents(tmp_path):
    user = User(id=uuid.uuid4(), role=UserRole.MENTEE)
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
