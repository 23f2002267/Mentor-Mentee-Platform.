"""Turning a User into the response the frontend expects, and other shared lookups."""

import uuid

from fastapi import Request
from pydantic import TypeAdapter, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import AdminAction, User
from app.models.enums import AccountStatus, AdminActionType, DocumentType, EscalationStatus, EscalationType, UserRole
from app.reference import INDUSTRY_LABELS, REJECTION_REASON_LABELS
from app.schemas.common import Email, Name, Password
from app.schemas.users import MenteeProfileOut, MentorProfileOut, NeedOut, ReviewFeedbackOut, UserOut


def first_name(full_name: str) -> str:
    return full_name.split()[0] if full_name.strip() else "there"


def find_user(session: Session, email: str) -> User | None:
    return session.scalar(select(User).where(User.email == email.strip().lower()))


def create_admin(session: Session, email: str, full_name: str, password: str) -> User:
    """Make a verified admin. Raises ValueError with a message for the person setting it up."""
    try:
        email = TypeAdapter(Email).validate_python(email)
        full_name = TypeAdapter(Name).validate_python(full_name)
        TypeAdapter(Password).validate_python(password)
    except ValidationError as exc:
        raise ValueError(exc.errors()[0]["msg"]) from exc
    if find_user(session, email) is not None:
        raise ValueError(f"An account with {email} already exists.")
    user = User(
        email=email, full_name=full_name, password_hash=hash_password(password),
        role=UserRole.ADMIN, status=AccountStatus.VERIFIED,
    )
    session.add(user)
    session.commit()
    return user


def ensure_admin(session: Session, email: str, password: str) -> User | None:
    """Create the first admin on startup. Does nothing once any admin exists, so a changed password stays."""
    if session.scalar(select(User.id).where(User.role == UserRole.ADMIN).limit(1)) is not None:
        return None
    return create_admin(session, email, "Admin", password)


def latest_review_action(session: Session, user: User) -> AdminAction | None:
    """The admin decision behind a REJECTED or RESTRICTED account: its newest REJECT or RESTRICT action."""
    action = AdminActionType.REJECT if user.status == AccountStatus.REJECTED else AdminActionType.RESTRICT
    return session.scalar(
        select(AdminAction)
        .where(AdminAction.target_user_id == user.id, AdminAction.action == action)
        .order_by(AdminAction.created_at.desc())
        .limit(1)
    )


def _feedback_out(action: AdminAction) -> ReviewFeedbackOut:
    return ReviewFeedbackOut(
        reason=REJECTION_REASON_LABELS.get(action.reason, "Other") if action.reason else "Other",
        feedback=action.feedback or "",
    )


def review_feedback(session: Session, user: User) -> ReviewFeedbackOut | None:
    if user.status not in (AccountStatus.REJECTED, AccountStatus.RESTRICTED):
        return None
    action = latest_review_action(session, user)
    return _feedback_out(action) if action else None


def review_feedback_map(session: Session, users: list[User]) -> dict[uuid.UUID, ReviewFeedbackOut]:
    """review_feedback for many users in one query, for lists (V-19)."""
    wanted = {
        user.id: AdminActionType.REJECT if user.status == AccountStatus.REJECTED else AdminActionType.RESTRICT
        for user in users
        if user.status in (AccountStatus.REJECTED, AccountStatus.RESTRICTED)
    }
    if not wanted:
        return {}
    actions = session.scalars(
        select(AdminAction)
        .where(AdminAction.target_user_id.in_(wanted), AdminAction.action.in_(set(wanted.values())))
        .order_by(AdminAction.created_at.desc())
    )
    found: dict[uuid.UUID, ReviewFeedbackOut] = {}
    for action in actions:  # newest first, so the first match per user is their latest
        if action.target_user_id not in found and wanted[action.target_user_id] == action.action:
            found[action.target_user_id] = _feedback_out(action)
    return found


def photo_link(request: Request, user: User) -> str | None:
    if not user.photo_url:
        return None
    return str(request.url_for("get_photo", filename=user.photo_url.removeprefix("photos/")))


def sorted_documents(user: User) -> list:
    return sorted(user.documents, key=lambda document: document.uploaded_at)


def build_user_out(
    session: Session, user: User, request: Request, feedback_map: dict[uuid.UUID, ReviewFeedbackOut] | None = None
) -> UserOut:
    """`feedback_map` comes from review_feedback_map when building many users at once."""
    profile = None
    if user.mentee_profile is not None:
        mentee = user.mentee_profile
        student_ids = [d for d in sorted_documents(user) if d.document_type == DocumentType.STUDENT_ID]
        needs = sorted(mentee.needs, key=lambda need: not need.is_primary)
        profile = MenteeProfileOut(
            roll_number=mentee.roll_number,
            academic_level=mentee.academic_level,
            other_description=mentee.other_description or "",
            needs=[
                NeedOut(primary=need.category.primary_category, name=need.category.name, is_primary=need.is_primary)
                for need in needs
            ],
            interests=[tag.name for tag in mentee.interests],
            about=mentee.about or "",
            document=student_ids[-1].original_filename if student_ids else None,
            waiting_for_admin=any(
                e.type == EscalationType.STALLED and e.status == EscalationStatus.OPEN for e in mentee.escalations
            ),
        )
    elif user.mentor_profile is not None:
        mentor = user.mentor_profile
        profile = MentorProfileOut(
            graduation_year=mentor.graduation_year,
            current_role=mentor.current_position,
            industry=INDUSTRY_LABELS[mentor.industry],
            profile_url=mentor.profile_url,
            years_experience=mentor.years_experience,
            capacity=mentor.capacity,
            capacity_prompt=mentor.pending_capacity_request is not None,
            domains=[category.name for category in mentor.domains],
            tags=[tag.name for tag in mentor.tags],
            about=mentor.about or "",
            availability=mentor.availability or "",
            proofs=[mentor.profile_url, *(d.original_filename for d in sorted_documents(user))],
        )
    return UserOut(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        role=user.role,
        status=user.status,
        created_at=user.created_at,
        photo=photo_link(request, user),
        must_change_password=user.must_change_password,
        review_feedback=feedback_map.get(user.id) if feedback_map is not None else review_feedback(session, user),
        profile=profile,
    )
