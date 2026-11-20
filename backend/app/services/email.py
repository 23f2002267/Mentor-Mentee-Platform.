"""Outgoing email (S1-4).

Two backends, chosen by EMAIL_BACKEND:
- console (development): logs each email and saves it as a text file in the outbox folder, so codes and
  temporary passwords can be read without a mail server. The app refuses to use it in production.
- smtp: sends through the configured mail server.

Emails are sent after the response, as background tasks, so a slow mail server never slows a request.
A failed send is logged, not raised.
"""

import logging
import re
import smtplib
from dataclasses import dataclass
from datetime import UTC, datetime
from email.message import EmailMessage

from app.core.config import get_settings

logger = logging.getLogger(__name__)


@dataclass
class Email:
    to: str
    subject: str
    body: str


def send_email(email: Email) -> None:
    settings = get_settings()
    try:
        if settings.email_backend == "smtp":
            _send_smtp(email)
        else:
            _save_to_outbox(email)
    except Exception:
        logger.exception("Could not send the email %r to %s", email.subject, email.to)


def _save_to_outbox(email: Email) -> None:
    settings = get_settings()
    settings.email_outbox_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S-%f")
    safe_to = re.sub(r"[^a-zA-Z0-9.@_-]", "_", email.to)
    path = settings.email_outbox_dir / f"{stamp}-{safe_to}.txt"
    path.write_text(f"From: {settings.email_from}\nTo: {email.to}\nSubject: {email.subject}\n\n{email.body}\n", encoding="utf-8")
    logger.info("Email to %s saved to %s: %s", email.to, path, email.subject)


def _send_smtp(email: Email) -> None:
    settings = get_settings()
    message = EmailMessage()
    message["From"] = settings.email_from
    message["To"] = email.to
    message["Subject"] = email.subject
    message.set_content(email.body)
    connect = smtplib.SMTP_SSL if settings.smtp_ssl else smtplib.SMTP
    with connect(settings.smtp_host, settings.smtp_port, timeout=15) as server:
        if settings.smtp_starttls and not settings.smtp_ssl:
            server.starttls()
        if settings.smtp_username:
            server.login(settings.smtp_username, settings.smtp_password or "")
        server.send_message(message)
    logger.info("Email to %s sent: %s", email.to, email.subject)


SIGN_OFF = "\n\nIITM BS Student Mentoring and Career Support"


def otp_email(to: str, name: str, code: str, minutes: int) -> Email:
    return Email(
        to=to,
        subject="Your verification code",
        body=f"Hi {name},\n\nYour verification code is {code}. It expires in {minutes} minutes.\n\n"
        f"If you didn't ask for this, you can ignore this email.{SIGN_OFF}",
    )


def temporary_password_email(to: str, name: str, password: str) -> Email:
    return Email(
        to=to,
        subject="Your temporary password",
        body=f"Hi {name},\n\nYour mentor application was received. Log in with this temporary password "
        f"and choose your own:\n\n{password}{SIGN_OFF}",
    )


def account_approved_email(to: str, name: str) -> Email:
    return Email(
        to=to,
        subject="Your account has been approved",
        body=f"Hi {name},\n\nAn administrator approved your account. You can now log in and use the platform.{SIGN_OFF}",
    )


def account_rejected_email(to: str, name: str, reason: str, feedback: str) -> Email:
    return Email(
        to=to,
        subject="Your registration needs changes",
        body=f"Hi {name},\n\nAn administrator reviewed your registration and asked for changes.\n\n"
        f"Reason: {reason}\n{feedback}\n\nLog in, update your details and send your request again.{SIGN_OFF}",
    )


def account_restricted_email(to: str, name: str, reason: str, feedback: str) -> Email:
    return Email(
        to=to,
        subject="Your account has been restricted",
        body=f"Hi {name},\n\nAn administrator restricted your account.\n\nReason: {reason}\n{feedback}\n\n"
        f"Contact the programme office if you have questions.{SIGN_OFF}",
    )
