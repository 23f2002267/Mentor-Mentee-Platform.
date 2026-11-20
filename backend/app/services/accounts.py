"""Registration, login and passwords (S1-3).

Registration takes two steps, so an account exists before its email code is checked (P-21):
- Mentee: register (details and student ID) -> account is PENDING_OTP and a code is emailed
  -> verify the code -> UNDER_REVIEW, and admins are notified.
- Mentor: send a code (account created as PENDING_OTP) -> register with the code, name, graduation year and
  profile details -> UNDER_REVIEW, and admins are notified. Any email can apply; the admin review decides.
Signing up again with an email whose account is still PENDING_OTP reuses that account (R-14).
"""

import re
import secrets
import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError
from app.core.rate_limit import limiter, too_many
from app.core.security import hash_password, verify_password
from app.models import (
    GuidanceCategory,
    MenteeGuidanceNeed,
    MenteeProfile,
    MentorProfile,
    OtpCode,
    Tag,
    User,
    VerificationDocument,
)
from app.models.common import utcnow
from app.models.enums import AcademicLevel, AccountStatus, DocumentType, Industry, OtpPurpose, PrimaryCategory, UserRole
from app.reference import ALL_TAGS, DOMAIN_TO_TAGS, INDUSTRY_BY_LABEL, MENTOR_DOMAINS, OTHER
from app.schemas.auth import MentorRegistrationIn
from app.services.notifications import notify_admins
from app.services.otp import issue_code, seconds_until_resend, verify_code
from app.services.storage import LocalStorage, clean_filename, save_document
from app.services.users import find_user, latest_review_action

DEFAULT_AVAILABILITY = "Weekday evenings"  # what the frontend gives new mentors
_dummy_hash: str | None = None


@dataclass
class CodeSent:
    user: User
    code: str | None  # None when the code sent moments ago is still in use and no new email is needed
    otp: OtpCode


# ---------- Shared lookups ----------

def category(session: Session, primary: PrimaryCategory, name: str) -> GuidanceCategory:
    found = session.scalar(
        select(GuidanceCategory).where(GuidanceCategory.primary_category == primary, GuidanceCategory.name == name)
    )
    if found is None:
        raise AppError(422, "INVALID_CATEGORY", f'"{name}" isn\'t an option under this primary category.')
    return found


def tags_named(session: Session, names: list[str]) -> list[Tag]:
    unknown = sorted(set(names) - ALL_TAGS)
    if unknown:
        raise AppError(422, "INVALID_TAG", f"Unknown topic: {', '.join(unknown)}.")
    found = {tag.name: tag for tag in session.scalars(select(Tag).where(Tag.name.in_(names)))}
    return [found[name] for name in dict.fromkeys(names)]


def mentor_domains(session: Session, names: list[str]) -> list[GuidanceCategory]:
    unknown = sorted(set(names) - MENTOR_DOMAINS)
    if unknown:
        raise AppError(422, "INVALID_DOMAIN", f"Unknown mentoring domain: {', '.join(unknown)}.")
    found = {
        c.name: c
        for c in session.scalars(select(GuidanceCategory).where(GuidanceCategory.name.in_(names), GuidanceCategory.name != OTHER))
    }
    return [found[name] for name in dict.fromkeys(names)]


def industry_from_label(label: str | None) -> Industry:
    if label is None:
        return Industry.OTHER
    if label not in INDUSTRY_BY_LABEL:
        raise AppError(422, "INVALID_INDUSTRY", f"Unknown industry: {label}.")
    return INDUSTRY_BY_LABEL[label]


def _latest_registration_code(session: Session, user: User | None) -> OtpCode | None:
    if user is None or user.id is None:
        return None
    return session.scalar(
        select(OtpCode)
        .where(OtpCode.user_id == user.id, OtpCode.purpose == OtpPurpose.REGISTRATION)
        .order_by(OtpCode.created_at.desc())
        .limit(1)
    )


def _ensure_code_can_be_sent(session: Session, user: User | None) -> None:
    """Raise before changing anything if the user asked for a code too recently."""
    wait = seconds_until_resend(_latest_registration_code(session, user), utcnow())
    if wait:
        raise AppError(429, "OTP_RESEND_TOO_SOON", f"Please wait {wait} seconds before asking for a new code.")


def _code_sent_moments_ago(session: Session, user: User | None) -> OtpCode | None:
    """The unused code sent within the resend wait, if any: still valid, so there's no need for another."""
    latest = _latest_registration_code(session, user)
    return latest if latest is not None and seconds_until_resend(latest, utcnow()) else None


CONFLICTS = {
    "uq_users_email": ("EMAIL_TAKEN", "An account with this email already exists."),
    "uq_mentee_profiles_roll_number": ("ROLL_NUMBER_TAKEN", "This roll number is already registered."),
}


def registration_conflict(exc: Exception) -> AppError | None:
    """Two sign-ups racing for the same email or roll number: the database refuses the second one.
    Turn that into the same 409 a slower second sign-up would get, instead of a 500 (V-07)."""
    if not isinstance(exc, IntegrityError):
        return None
    constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
    if constraint not in CONFLICTS:
        return None
    code, message = CONFLICTS[constraint]
    return AppError(409, code, message)


def _pending(session: Session, email: str, role: UserRole) -> User:
    user = find_user(session, email)
    if user is None or user.role != role or user.status != AccountStatus.PENDING_OTP:
        raise AppError(400, "NO_PENDING_REGISTRATION", "There's no registration waiting for a code with this email.")
    return user


# ---------- Mentee registration ----------

def register_mentee(
    session: Session,
    storage: LocalStorage,
    *,
    email: str,
    full_name: str,
    roll_number: str,
    password: str,
    academic_level: AcademicLevel,
    primary: PrimaryCategory,
    secondary: str | None,
    other_description: str | None,
    document: bytes,
    document_name: str | None,
) -> CodeSent:
    domain = get_settings().mentee_email_domain
    local, _, email_domain = email.partition("@")
    if email_domain != domain or not re.fullmatch(r"[a-z0-9._-]+", local):
        raise AppError(422, "INVALID_EMAIL", f"Only @{domain} addresses can register.")
    roll_number = roll_number.strip()
    if not roll_number:  # V-05
        raise AppError(422, "ROLL_NUMBER_REQUIRED", "Enter your roll number.")

    existing = find_user(session, email)
    if existing is not None and not (existing.role == UserRole.MENTEE and existing.status == AccountStatus.PENDING_OTP):
        raise AppError(409, "EMAIL_TAKEN", "An account with this email already exists.")
    roll_owner = session.scalar(select(MenteeProfile).where(MenteeProfile.roll_number == roll_number))
    if roll_owner is not None and (existing is None or roll_owner.user_id != existing.id):
        raise AppError(409, "ROLL_NUMBER_TAKEN", "This roll number is already registered.")

    need_name = OTHER if primary == PrimaryCategory.OTHER else (secondary or "").strip()
    if not need_name:
        raise AppError(422, "SECONDARY_REQUIRED", "Select a secondary category.")
    need_category = category(session, primary, need_name)
    manual_matching = need_name == OTHER
    other_description = (other_description or "").strip()
    if manual_matching and not other_description:
        raise AppError(422, "DESCRIPTION_REQUIRED", "Describe what you need, so an admin can pair you manually.")
    # Going back and continuing within 30 seconds keeps the code already sent instead of refusing (V-04).
    recent_code = _code_sent_moments_ago(session, existing)

    # Check and save the new student ID before touching the old one, so a bad file changes nothing (V-02).
    user_id = existing.id if existing is not None else uuid.uuid4()
    stored = save_document(storage, user_id, document)

    user = existing or User(id=user_id, role=UserRole.MENTEE, status=AccountStatus.PENDING_OTP)
    user.email = email
    user.full_name = full_name
    user.password_hash = hash_password(password)
    profile = user.mentee_profile or MenteeProfile()
    profile.roll_number = roll_number
    profile.academic_level = academic_level
    profile.other_description = other_description if manual_matching else None
    old_files = []
    try:
        if profile.needs:  # signing up again: remove the old need first, so two primaries never exist together
            profile.needs.clear()
            session.flush()
        profile.needs.append(MenteeGuidanceNeed(category=need_category, is_primary=True))
        user.mentee_profile = profile

        for old in list(user.documents):  # a fresh sign-up replaces the earlier upload
            old_files.append(old.file_url)
            session.delete(old)
        user.documents = [
            VerificationDocument(
                document_type=DocumentType.STUDENT_ID,
                file_url=stored.key,
                original_filename=clean_filename(document_name, stored),
                file_type=stored.content_type,
                size_bytes=stored.size_bytes,
            )
        ]
        session.add(user)
        session.flush()
        if recent_code is not None:
            code, otp = None, recent_code
        else:
            code, otp = issue_code(session, user, OtpPurpose.REGISTRATION)
        session.commit()
    except Exception as exc:
        session.rollback()
        storage.delete(stored.key)  # nothing points at the new file any more
        conflict = registration_conflict(exc)
        if conflict is not None:
            raise conflict from exc
        raise
    for key in old_files:  # only now that the new upload is saved
        storage.delete(key)
    return CodeSent(user=user, code=code, otp=otp)


def verify_mentee_registration(session: Session, email: str, code: str) -> User:
    user = _pending(session, email, UserRole.MENTEE)
    verify_code(session, user, OtpPurpose.REGISTRATION, code)
    user.status = AccountStatus.UNDER_REVIEW
    notify_admins(session, f"New mentee registration: {user.full_name}.", "/admin/mentees?tab=new")
    session.commit()
    return user


def resend_code(session: Session, email: str) -> CodeSent:
    user = find_user(session, email)
    if user is None or user.status != AccountStatus.PENDING_OTP:
        raise AppError(400, "NO_PENDING_REGISTRATION", "There's no registration waiting for a code with this email.")
    code, otp = issue_code(session, user, OtpPurpose.REGISTRATION)
    session.commit()
    return CodeSent(user=user, code=code, otp=otp)


# ---------- Mentor registration ----------

def start_mentor_registration(session: Session, email: str) -> CodeSent:
    existing = find_user(session, email)
    if existing is not None and not (existing.role == UserRole.MENTOR and existing.status == AccountStatus.PENDING_OTP):
        raise AppError(409, "EMAIL_TAKEN", "An account with this email already exists.")
    _ensure_code_can_be_sent(session, existing)
    # The name arrives with the sign-up form; until then the code email greets the mentor as "there".
    user = existing or User(full_name="", email=email, role=UserRole.MENTOR, status=AccountStatus.PENDING_OTP)
    try:
        session.add(user)
        session.flush()
        code, otp = issue_code(session, user, OtpPurpose.REGISTRATION)
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        conflict = registration_conflict(exc)
        if conflict is not None:
            raise conflict from exc
        raise
    return CodeSent(user=user, code=code, otp=otp)


def complete_mentor_registration(session: Session, data: MentorRegistrationIn) -> tuple[User, str | None]:
    """Returns the user and, when no password was given, the temporary password to email them."""
    user = _pending(session, data.email, UserRole.MENTOR)
    domains = mentor_domains(session, data.domains)
    industry = industry_from_label(data.industry)
    verify_code(session, user, OtpPurpose.REGISTRATION, data.otp)

    temporary_password = None
    if data.password:
        user.password_hash = hash_password(data.password)
    else:
        temporary_password = secrets.token_urlsafe(9)
        user.password_hash = hash_password(temporary_password)
        user.must_change_password = True

    tag_names = list(dict.fromkeys(tag for domain in data.domains for tag in DOMAIN_TO_TAGS.get(domain, [])))
    user.full_name = data.full_name
    user.mentor_profile = MentorProfile(
        graduation_year=data.graduation_year,
        current_position=data.current_role,
        industry=industry,
        profile_url=data.profile_url,
        years_experience=data.years_experience,
        capacity=1,
        availability=DEFAULT_AVAILABILITY,
        domains=domains,
        tags=tags_named(session, tag_names),
    )
    user.status = AccountStatus.UNDER_REVIEW
    notify_admins(session, f"New mentor application: {user.full_name}.", "/admin/mentors?tab=new")
    session.commit()
    return user, temporary_password


# ---------- Login and passwords ----------

def _timing_safe_dummy_check(password: str) -> None:
    """Spend the same time on unknown emails as on wrong passwords, so emails can't be probed by timing."""
    global _dummy_hash
    if _dummy_hash is None:
        _dummy_hash = hash_password(secrets.token_hex(8))
    verify_password(password, _dummy_hash)


MAX_FAILED_LOGINS, FAILED_LOGIN_WINDOW = 5, 15 * 60


def authenticate(session: Session, email: str, password: str) -> User:
    # After 5 failed logins for one email within 15 minutes, that email is locked out until the window
    # passes, whichever address the attempts come from (V-11).
    failures = f"login-failures:{email.strip().lower()}"
    if get_settings().rate_limit_enabled:
        wait = limiter.wait_time(failures, MAX_FAILED_LOGINS, FAILED_LOGIN_WINDOW)
        if wait:
            raise too_many(wait, "Too many failed logins for this account.")
    user = find_user(session, email)
    if user is None:
        _timing_safe_dummy_check(password)
    if user is None or not verify_password(password, user.password_hash):
        limiter.record(failures)
        raise AppError(401, "INVALID_CREDENTIALS", "Email or password is incorrect.")
    limiter.clear(failures)
    if user.status == AccountStatus.PENDING_OTP:
        raise AppError(403, "EMAIL_NOT_VERIFIED", "Finish verifying your email before logging in.")
    if user.status == AccountStatus.RESTRICTED:
        raise restricted_error(session, user)
    return user


def restricted_error(session: Session, user: User) -> AppError:
    action = latest_review_action(session, user)
    detail = action.feedback if action and action.feedback else "Contact the programme office."
    return AppError(403, "ACCOUNT_RESTRICTED", f"This account is restricted. {detail}")


def change_password(session: Session, user: User, current: str, new: str) -> None:
    if not verify_password(current, user.password_hash):
        raise AppError(400, "WRONG_PASSWORD", "Your current password is incorrect.")
    user.password_hash = hash_password(new)
    user.must_change_password = False
    session.commit()
