"""One-time email codes (OTP).

Codes are 6 digits, stored only as an HMAC (keyed with SECRET_KEY), valid for OTP_VALID_MINUTES and
used once. A new code can be requested after OTP_RESEND_SECONDS and replaces the previous one.
After OTP_MAX_ATTEMPTS wrong guesses, the code stops working and a new one is needed.
"""

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError
from app.models import OtpCode, User
from app.models.common import utcnow
from app.models.enums import OtpPurpose


def generate_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def hash_code(code: str) -> str:
    return hmac.new(get_settings().secret_key.encode("utf-8"), code.encode("utf-8"), hashlib.sha256).hexdigest()


def seconds_until_resend(latest: OtpCode | None, now: datetime) -> int:
    """How long the user must wait before asking for another code (0 if they can ask now)."""
    if latest is None or latest.used_at is not None:
        return 0
    available = latest.created_at + timedelta(seconds=get_settings().otp_resend_seconds)
    return max(0, int((available - now).total_seconds() + 0.999))


def check_code(otp: OtpCode | None, code: str, now: datetime) -> str | None:
    """None if `code` is right. Otherwise the error code explaining why not. Doesn't change `otp`."""
    settings = get_settings()
    if otp is None or otp.used_at is not None:
        return "OTP_NOT_FOUND"
    if otp.expires_at <= now:
        return "OTP_EXPIRED"
    if otp.attempts >= settings.otp_max_attempts:
        return "OTP_TOO_MANY_ATTEMPTS"
    if not hmac.compare_digest(otp.code_hash, hash_code(code)):
        return "OTP_INVALID"
    return None


def latest_code(session: Session, user: User, purpose: OtpPurpose) -> OtpCode | None:
    return session.scalar(
        select(OtpCode)
        .where(OtpCode.user_id == user.id, OtpCode.purpose == purpose)
        .order_by(OtpCode.created_at.desc())
        .limit(1)
    )


def issue_code(session: Session, user: User, purpose: OtpPurpose) -> tuple[str, OtpCode]:
    """Create a new code for `user`, replacing any unused one. Raises if they asked again too soon."""
    settings = get_settings()
    now = utcnow()
    latest = latest_code(session, user, purpose)
    wait = seconds_until_resend(latest, now)
    if wait:
        raise AppError(429, "OTP_RESEND_TOO_SOON", f"Please wait {wait} seconds before asking for a new code.")
    if latest is not None and latest.used_at is None:
        latest.used_at = now  # retire the old code
    code = generate_code()
    otp = OtpCode(
        user=user,
        purpose=purpose,
        code_hash=hash_code(code),
        created_at=now,
        expires_at=now + timedelta(minutes=settings.otp_valid_minutes),
    )
    session.add(otp)
    return code, otp


ERROR_MESSAGES = {
    "OTP_NOT_FOUND": (400, "There's no active code. Ask for a new one."),
    "OTP_EXPIRED": (400, "That code has expired. Ask for a new one."),
    "OTP_TOO_MANY_ATTEMPTS": (429, "Too many wrong codes. Ask for a new one."),
}


def verify_code(session: Session, user: User, purpose: OtpPurpose, code: str) -> None:
    """Accept the code and mark it used, or raise. A wrong guess is counted and saved before raising."""
    now = utcnow()
    otp = latest_code(session, user, purpose)
    problem = check_code(otp, code, now)
    if problem == "OTP_INVALID":
        otp.attempts += 1
        session.commit()
        left = get_settings().otp_max_attempts - otp.attempts
        if left <= 0:
            raise AppError(429, "OTP_TOO_MANY_ATTEMPTS", "Too many wrong codes. Ask for a new one.")
        raise AppError(400, "OTP_INVALID", f"That code is wrong. {left} {'try' if left == 1 else 'tries'} left.")
    if problem:
        status, message = ERROR_MESSAGES[problem]
        raise AppError(status, problem, message)
    otp.used_at = now
