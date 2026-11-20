"""The admin verification desk (S1-6): account lists, account details, and approve, reject, restrict and lift.

Each decision is recorded in admin_actions (the audit trail), notifies or emails the person the way the
frontend's dummy store does, and is only allowed from the right status:

    approve, reject      UNDER_REVIEW -> VERIFIED or REJECTED
    restrict             VERIFIED     -> RESTRICTED
    lift restriction     RESTRICTED   -> VERIFIED
"""

import uuid

from fastapi import Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.errors import AppError
from app.models.common import utcnow
from app.models import AdminAction, MenteeGuidanceNeed, MenteeProfile, MentorProfile, Mentorship, MentorshipSession, User
from app.models.enums import (
    AcademicLevel,
    AccountStatus,
    AdminActionType,
    EscalationStatus,
    MentorshipStatus,
    RejectionReason,
    SessionStatus,
    UserRole,
)
from app.reference import ACADEMIC_LEVEL_LABELS, INDUSTRY_LABELS, REJECTION_REASON_BY_LABEL, REJECTION_REASON_LABELS
from app.schemas.admin import ActionOut, AdminUserDetail, AdminUserRow, MentorshipSummary
from app.schemas.users import DocumentOut
from app.services.accounts import industry_from_label
from app.services.email import Email, account_approved_email, account_rejected_email, account_restricted_email
from app.services.escalations import open_stalled_request, queue_for_manual_matching
from app.services.matching import active_counts
from app.services.notifications import notify
from app.services.sessions import feedback_entries
from app.services.users import build_user_out, review_feedback_map

ALLOWED_FROM = {
    AdminActionType.APPROVE: {AccountStatus.UNDER_REVIEW},
    AdminActionType.REJECT: {AccountStatus.UNDER_REVIEW},
    AdminActionType.RESTRICT: {AccountStatus.VERIFIED},
    AdminActionType.LIFT_RESTRICTION: {AccountStatus.RESTRICTED},
}
VERBS = {
    AdminActionType.APPROVE: "approved",
    AdminActionType.REJECT: "rejected",
    AdminActionType.RESTRICT: "restricted",
    AdminActionType.LIFT_RESTRICTION: "un-restricted",
}
# Accounts an admin lists by default: everything except sign-ups that never verified their email.
LISTED_STATUSES = [AccountStatus.UNDER_REVIEW, AccountStatus.VERIFIED, AccountStatus.REJECTED, AccountStatus.RESTRICTED]


def check_decision(user: User, action: AdminActionType) -> None:
    if user.role == UserRole.ADMIN:
        raise AppError(400, "CANNOT_CHANGE_ADMIN", "Admin accounts can't be changed here.")
    if user.status not in ALLOWED_FROM[action]:
        status = user.status.value.replace("_", " ").lower()
        raise AppError(409, "INVALID_STATUS", f"This account is {status}, so it can't be {VERBS[action]}.")


def reason_from(text: str) -> RejectionReason:
    """Accepts the frontend's label ("Invalid proof") or the enum name (INVALID_PROOF)."""
    if text in REJECTION_REASON_BY_LABEL:
        return REJECTION_REASON_BY_LABEL[text]
    try:
        return RejectionReason(text)
    except ValueError as exc:
        raise AppError(422, "INVALID_REASON", 'Reason must be "Invalid proof", "Incomplete details" or "Other".') from exc


def home_link(user: User) -> str:
    return "/mentor/dashboard" if user.role == UserRole.MENTOR else "/mentee/dashboard"


def get_account(session: Session, user_id: uuid.UUID) -> User:
    user = session.get(User, user_id)
    if user is None or user.status == AccountStatus.PENDING_OTP:
        raise AppError(404, "NOT_FOUND", "Account not found.")
    return user


# ---------- Lists and details ----------

def _completed_sessions(session: Session, mentee_ids: list[uuid.UUID]) -> dict[uuid.UUID, int]:
    if not mentee_ids:
        return {}
    rows = session.execute(
        select(Mentorship.mentee_id, func.count(MentorshipSession.id))
        .join(MentorshipSession, MentorshipSession.mentorship_id == Mentorship.id)
        .where(Mentorship.mentee_id.in_(mentee_ids), MentorshipSession.status == SessionStatus.COMPLETED)
        .group_by(Mentorship.mentee_id)
    )
    return dict(rows.all())


def _active_mentor_names(session: Session, mentee_ids: list[uuid.UUID]) -> dict[uuid.UUID, str]:
    if not mentee_ids:
        return {}
    rows = session.execute(
        select(Mentorship.mentee_id, User.full_name)
        .join(User, User.id == Mentorship.mentor_id)
        .where(Mentorship.mentee_id.in_(mentee_ids), Mentorship.status == MentorshipStatus.ACTIVE)
    )
    return dict(rows.all())


def _row(session: Session, request: Request, user: User, extras: dict, feedback: dict) -> AdminUserRow:
    return AdminUserRow(**build_user_out(session, user, request, feedback_map=feedback).model_dump(), **extras)


def search_text(user: User) -> str:
    """What the admin search box looks through, as on the frontend's lists (V-20)."""
    if user.mentor_profile:
        p = user.mentor_profile
        return " ".join([user.full_name, INDUSTRY_LABELS[p.industry], p.current_position, *(t.name for t in p.tags)])
    if user.mentee_profile:
        p = user.mentee_profile
        return " ".join([user.full_name, user.email, p.roll_number, ACADEMIC_LEVEL_LABELS[p.academic_level]])
    return " ".join([user.full_name, user.email])


def list_accounts(
    session: Session,
    request: Request,
    role: UserRole,
    statuses: list[AccountStatus] | None = None,
    search: str | None = None,
    industry: str | None = None,
    level: AcademicLevel | None = None,
) -> list[AdminUserRow]:
    if role == UserRole.ADMIN:
        raise AppError(422, "INVALID_ROLE", "List mentors or mentees.")
    # Everything a row needs is loaded up front, so the list takes the same few queries for any
    # number of accounts (V-19).
    query = (
        select(User)
        .where(User.role == role, User.status.in_(statuses or LISTED_STATUSES))
        .options(
            selectinload(User.documents),
            selectinload(User.mentor_profile).selectinload(MentorProfile.tags),
            selectinload(User.mentor_profile).selectinload(MentorProfile.domains),
            selectinload(User.mentee_profile).selectinload(MenteeProfile.needs).selectinload(MenteeGuidanceNeed.category),
            selectinload(User.mentee_profile).selectinload(MenteeProfile.interests),
        )
        .order_by(User.created_at.desc())
    )
    if industry is not None:
        query = query.join(User.mentor_profile).where(MentorProfile.industry == industry_from_label(industry))
    if level is not None:
        query = query.join(User.mentee_profile).where(MenteeProfile.academic_level == level)
    users = list(session.scalars(query))

    term = (search or "").strip().lower()
    if term:
        users = [user for user in users if term in search_text(user).lower()]

    ids = [user.id for user in users]
    feedback = review_feedback_map(session, users)
    if role == UserRole.MENTOR:
        counts = active_counts(session, ids)
        return [_row(session, request, user, {"active_mentees": counts.get(user.id, 0)}, feedback) for user in users]
    names, sessions = _active_mentor_names(session, ids), _completed_sessions(session, ids)
    return [
        _row(session, request, user, {"mentor_name": names.get(user.id), "completed_sessions": sessions.get(user.id, 0)}, feedback)
        for user in users
    ]


def account_detail(session: Session, request: Request, user: User) -> AdminUserDetail:
    is_mentor = user.role == UserRole.MENTOR
    own_column = Mentorship.mentor_id if is_mentor else Mentorship.mentee_id
    mentorships = session.scalars(
        select(Mentorship)
        .where(own_column == user.id, Mentorship.status.in_([MentorshipStatus.ACTIVE, MentorshipStatus.ENDED]))
        .order_by(Mentorship.started_at.desc())
    ).all()
    meetings = dict(
        session.execute(
            select(MentorshipSession.mentorship_id, func.count())
            .where(MentorshipSession.mentorship_id.in_([m.id for m in mentorships]), MentorshipSession.status == SessionStatus.COMPLETED)
            .group_by(MentorshipSession.mentorship_id)
        ).all()
    ) if mentorships else {}
    actions = session.scalars(
        select(AdminAction).where(AdminAction.target_user_id == user.id).order_by(AdminAction.created_at.desc())
    ).all()

    extras: dict = {}
    if is_mentor:
        extras["active_mentees"] = active_counts(session, [user.id]).get(user.id, 0)
    elif user.role == UserRole.MENTEE:
        extras["mentor_name"] = _active_mentor_names(session, [user.id]).get(user.id)
        extras["completed_sessions"] = _completed_sessions(session, [user.id]).get(user.id, 0)

    return AdminUserDetail(
        **build_user_out(session, user, request).model_dump(),
        **extras,
        documents=[DocumentOut.model_validate(d, from_attributes=True) for d in sorted(user.documents, key=lambda d: d.uploaded_at)],
        mentorships=[
            MentorshipSummary(
                id=m.id,
                status=m.status,
                counterpart_id=m.mentee_id if is_mentor else m.mentor_id,
                counterpart_name=(m.mentee.user if is_mentor else m.mentor.user).full_name,
                started_at=m.started_at,
                ended_at=m.ended_at,
                meeting_count=meetings.get(m.id, 0),
            )
            for m in mentorships
        ],
        feedback=feedback_entries(session, user),
        actions=[
            ActionOut(
                action=a.action,
                reason=REJECTION_REASON_LABELS.get(a.reason) if a.reason else None,
                feedback=a.feedback,
                admin_name=a.admin.full_name,
                created_at=a.created_at,
            )
            for a in actions
        ],
    )


# ---------- Decisions ----------

def _first_name(user: User) -> str:
    return user.full_name.split()[0] if user.full_name.strip() else "there"


def approve(session: Session, admin: User, user: User) -> Email:
    check_decision(user, AdminActionType.APPROVE)
    user.status = AccountStatus.VERIFIED
    session.add(AdminAction(admin=admin, target_user=user, action=AdminActionType.APPROVE))
    notify(session, user.id, "Your account has been approved. Welcome aboard!", home_link(user))

    # A mentee whose need is "Other" skips automatic matching and goes to the admin queue (R-06).
    if user.mentee_profile is not None:
        queue_for_manual_matching(session, user.mentee_profile)
    session.commit()
    return account_approved_email(user.email, _first_name(user))


def reject(session: Session, admin: User, user: User, reason_text: str, feedback: str) -> Email:
    check_decision(user, AdminActionType.REJECT)
    reason = reason_from(reason_text)
    user.status = AccountStatus.REJECTED
    session.add(AdminAction(admin=admin, target_user=user, action=AdminActionType.REJECT, reason=reason, feedback=feedback))
    session.commit()
    return account_rejected_email(user.email, _first_name(user), REJECTION_REASON_LABELS[reason], feedback)


def _close_open_requests(session: Session, admin: User, user: User) -> None:
    """A restricted account can't log in, so its open requests can't be answered (V-13).

    A restricted mentor's incoming requests are declined, and each mentee is told to try another mentor
    (in the same words as when a mentor fills up). A restricted mentee's sent requests are withdrawn, and
    their request to the admin team is closed, since it can no longer be assigned (V-23).
    Active mentorships are left as they are: what should happen to them is open question X-20.
    """
    column = Mentorship.mentor_id if user.role == UserRole.MENTOR else Mentorship.mentee_id
    now = utcnow()
    for request in session.scalars(
        select(Mentorship).where(column == user.id, Mentorship.status == MentorshipStatus.REQUESTED)
    ):
        request.responded_at = now
        if user.role == UserRole.MENTOR:
            request.status = MentorshipStatus.DECLINED
            notify(session, request.mentee_id, f"{user.full_name} is no longer available. Try another mentor.", "/mentee/mentor")
        else:
            request.status = MentorshipStatus.WITHDRAWN
    stalled = open_stalled_request(session, user.id) if user.role == UserRole.MENTEE else None
    if stalled is not None:
        stalled.status = EscalationStatus.REJECTED
        stalled.resolved_by = admin.id
        stalled.resolved_at = now


def restrict(session: Session, admin: User, user: User, reason_text: str, feedback: str) -> Email:
    check_decision(user, AdminActionType.RESTRICT)
    reason = reason_from(reason_text)
    user.status = AccountStatus.RESTRICTED
    session.add(AdminAction(admin=admin, target_user=user, action=AdminActionType.RESTRICT, reason=reason, feedback=feedback))
    _close_open_requests(session, admin, user)
    session.commit()
    return account_restricted_email(user.email, _first_name(user), REJECTION_REASON_LABELS[reason], feedback)


def lift_restriction(session: Session, admin: User, user: User) -> None:
    check_decision(user, AdminActionType.LIFT_RESTRICTION)
    user.status = AccountStatus.VERIFIED
    session.add(AdminAction(admin=admin, target_user=user, action=AdminActionType.LIFT_RESTRICTION))
    notify(session, user.id, "The restriction on your account has been lifted.", home_link(user))
    session.commit()
