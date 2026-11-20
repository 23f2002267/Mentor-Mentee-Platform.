"""Emails reach the outbox or the mail server, email codes follow their rules, and production settings are checked."""

from datetime import UTC, datetime, timedelta

import pytest

from app.core.config import DEV_SECRET_KEY, Settings, check_production_settings, get_settings
from app.models import OtpCode
from app.services import email as email_service
from app.services.email import Email, otp_email, send_email
from app.services.otp import check_code, generate_code, hash_code, seconds_until_resend

NOW = datetime(2026, 11, 16, 10, 0, tzinfo=UTC)


@pytest.fixture
def settings(monkeypatch, tmp_path):
    settings = get_settings()
    monkeypatch.setattr(settings, "email_outbox_dir", tmp_path / "outbox")
    monkeypatch.setattr(settings, "email_backend", "console")
    return settings


def test_console_email_is_saved_to_the_outbox(settings):
    send_email(otp_email("21f1000123@ds.study.iitm.ac.in", "Priya", "123456", 10))

    [saved] = list(settings.email_outbox_dir.iterdir())
    text = saved.read_text(encoding="utf-8")
    assert "To: 21f1000123@ds.study.iitm.ac.in" in text
    assert "Your verification code is 123456" in text


def test_smtp_email_goes_to_the_mail_server(settings, monkeypatch):
    sent = []

    class FakeSMTP:
        def __init__(self, host, port, timeout):
            sent.append(("connect", host, port))

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def starttls(self):
            sent.append(("starttls",))

        def login(self, username, password):
            sent.append(("login", username))

        def send_message(self, message):
            sent.append(("send", message["To"], message["Subject"]))

    monkeypatch.setattr(settings, "email_backend", "smtp")
    monkeypatch.setattr(settings, "smtp_username", "mailer")
    monkeypatch.setattr(email_service.smtplib, "SMTP", FakeSMTP)

    send_email(Email(to="a@b.co", subject="Hi", body="Body"))

    assert ("send", "a@b.co", "Hi") in sent
    assert ("starttls",) in sent and ("login", "mailer") in sent


def test_a_failed_send_is_logged_not_raised(settings, monkeypatch, caplog):
    monkeypatch.setattr(settings, "email_backend", "smtp")

    def broken(*args, **kwargs):
        raise OSError("mail server down")

    monkeypatch.setattr(email_service.smtplib, "SMTP", broken)

    send_email(Email(to="a@b.co", subject="Hi", body="Body"))

    assert "Could not send the email" in caplog.text


def test_codes_are_six_digits_and_stored_only_as_a_hash():
    codes = {generate_code() for _ in range(200)}
    assert all(len(code) == 6 and code.isdigit() for code in codes)
    assert len(codes) > 150
    assert hash_code("123456") == hash_code("123456") != "123456"


def make_otp(code="123456", created=NOW, expires=NOW + timedelta(minutes=10), attempts=0, used=None) -> OtpCode:
    return OtpCode(code_hash=hash_code(code), created_at=created, expires_at=expires, attempts=attempts, used_at=used)


def test_code_checks():
    assert check_code(make_otp(), "123456", NOW) is None
    assert check_code(make_otp(), "654321", NOW) == "OTP_INVALID"
    assert check_code(None, "123456", NOW) == "OTP_NOT_FOUND"
    assert check_code(make_otp(used=NOW), "123456", NOW) == "OTP_NOT_FOUND"
    assert check_code(make_otp(expires=NOW), "123456", NOW) == "OTP_EXPIRED"
    assert check_code(make_otp(attempts=5), "123456", NOW) == "OTP_TOO_MANY_ATTEMPTS"


def test_a_new_code_needs_a_30_second_wait():
    assert seconds_until_resend(None, NOW) == 0
    assert seconds_until_resend(make_otp(created=NOW), NOW) == 30
    assert seconds_until_resend(make_otp(created=NOW), NOW + timedelta(seconds=29.5)) == 1
    assert seconds_until_resend(make_otp(created=NOW), NOW + timedelta(seconds=30)) == 0
    assert seconds_until_resend(make_otp(created=NOW, used=NOW), NOW) == 0


def test_production_refuses_development_settings():
    with pytest.raises(RuntimeError) as error:
        check_production_settings(Settings(environment="production", secret_key=DEV_SECRET_KEY, email_backend="console"))
    assert all(name in str(error.value) for name in ("SECRET_KEY", "EMAIL_BACKEND", "ADMIN_PASSWORD"))

    check_production_settings(
        Settings(environment="production", secret_key="x" * 40, email_backend="smtp", admin_password="a-real-password")
    )
    check_production_settings(Settings(environment="development"))
