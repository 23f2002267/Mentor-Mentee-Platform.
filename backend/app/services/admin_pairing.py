"""Admin manual pairing (S1-10) and the admin overview numbers (S1-12)."""

import uuid

from fastapi import Request
from sqlalchemy import exists, func, select
from sqlalchemy.orm import Session, selectinload

from app.core.errors import AppError
from app.models import AdminAction, Escalation, MenteeGuidanceNeed, MenteeProfile, Mentorship, User
from app.models.common import utcnow
from app.models.enums import AccountStatus, AdminActionType, EscalationStatus, EscalationType, MentorshipStatus, UserRole
from app.schemas.admin import EscalationOut, OverviewOut
from app.services.admin_accounts import reason_from
from app.services.mentorship_requests import activate, commit_match, lock_people
from app.services.notifications import notify
from app.services.users import build_user_out, review_feedback_map


def escalation_out(
    session: Session, request: Request, escalation: Escalation, feedback_map: dict | None = None
) -> EscalationOut:
    return EscalationOut(
        id=escalation.id,
        type=escalation.type,
        status=escalation.status,
        requested_topic=escalation.requested_topic,
        reason=escalation.reason,
        message=escalation.message,
        created_at=escalation.created_at,
        author_name=escalation.author.full_name,
        mentee=build_user_out(session, escalation.mentee.user, request, feedback_map),
    )


def open_escalations(session: Session, request: Request) -> list[EscalationOut]:
    """Oldest first, so the longest waits are handled first (as on the frontend's overview).

    Everything a row needs is loaded up front, so the queue costs the same few queries at any length (V-24).
    """
    escalations = list(
        session.scalars(
            select(Escalation)
            .where(Escalation.status == EscalationStatus.OPEN)
            .order_by(Escalation.created_at)
            .options(
                selectinload(Escalation.author),
                selectinload(Escalation.mentee).selectinload(MenteeProfile.user).selectinload(User.documents),
                selectinload(Escalation.mentee).selectinload(MenteeProfile.needs).selectinload(MenteeGuidanceNeed.category),
                selectinload(Escalation.mentee).selectinload(MenteeProfile.interests),
            )
        )
    )
    feedback = review_feedback_map(session, [e.mentee.user for e in escalations])
    return [escalation_out(session, request, e, feedback) for e in escalations]


def _open_stalled(session: Session, escalation_id: uuid.UUID, mentor_id: uuid.UUID | None = None) -> Escalation:
    mentee_id = session.scalar(select(Escalation.mentee_id).where(Escalation.id == escalation_id))
    lock_people(session, mentee_id, mentor_id)  # same order as a mentor accepting (V-22)
    escalation = session.scalar(
        select(Escalation).where(Escalation.id == escalation_id).with_for_update().execution_options(populate_existing=True)
    )
    if escalation is None:
        raise AppError(404, "NOT_FOUND", "Request not found.")
    if escalation.status != EscalationStatus.OPEN:
        raise AppError(409, "ESCALATION_CLOSED", "This request has already been resolved or rejected.")
    return escalation


def assign(session: Session, admin: User, escalation_id: uuid.UUID, mentor_id: uuid.UUID) -> Escalation:
    """Pair a waiting mentee with a mentor. Same rules and side effects as a mentor accepting (R-04)."""
    escalation = _open_stalled(session, escalation_id, mentor_id)
    if escalation.type != EscalationType.STALLED:
        raise AppError(409, "NOT_STALLED", "Only a mentee waiting for a mentor can be assigned one.")
    mentor_user = session.get(User, mentor_id)
    if mentor_user is None or mentor_user.role != UserRole.MENTOR:
        raise AppError(404, "NOT_FOUND", "Mentor not found.")

    mentee = escalation.mentee
    # Reuse an open request to the same mentor, if there is one, instead of creating a second.
    mentorship = session.scalar(
        select(Mentorship).where(
            Mentorship.mentee_id == mentee.user_id,
            Mentorship.mentor_id == mentor_id,
            Mentorship.status == MentorshipStatus.REQUESTED,
        )
    ) or Mentorship(mentee=mentee, mentor=mentor_user.mentor_profile, status=MentorshipStatus.REQUESTED)
    session.add(mentorship)
    mentorship.assigned_by = admin.id
    activate(session, mentorship, mentor_user, resolved_by=admin.id)
    session.add(AdminAction(admin=admin, target_user=mentee.user, action=AdminActionType.ASSIGN_MENTOR, escalation=escalation))
    notify(
        session,
        mentee.user_id,
        f"An admin matched you with {mentor_user.full_name}. Contact details and chat are unlocked.",
        "/mentee/dashboard",
    )
    notify(session, mentor_id, f"An admin assigned {mentee.user.full_name} to you.", "/mentor/dashboard")
    commit_match(session)
    return escalation


def reject(session: Session, admin: User, escalation_id: uuid.UUID, reason_text: str, feedback: str) -> Escalation:
    escalation = _open_stalled(session, escalation_id)
    reason = reason_from(reason_text)
    escalation.status = EscalationStatus.REJECTED
    escalation.resolved_by = admin.id
    escalation.resolved_at = utcnow()
    session.add(
        AdminAction(
            admin=admin,
            target_user=escalation.author,
            action=AdminActionType.REJECT_ESCALATION,
            reason=reason,
            feedback=feedback,
            escalation=escalation,
        )
    )
    notify(session, escalation.author_id, f"An admin rejected your request: {feedback}")
    session.commit()
    return escalation


def overview(session: Session) -> OverviewOut:
    by_role_status = session.execute(
        select(User.role, User.status, func.count()).where(User.status != AccountStatus.PENDING_OTP).group_by(User.role, User.status)
    ).all()

    def count(role=None, status=None) -> int:
        return sum(n for r, s, n in by_role_status if (role is None or r == role) and (status is None or s == status))

    open_by_type = dict(
        session.execute(
            select(Escalation.type, func.count()).where(Escalation.status == EscalationStatus.OPEN).group_by(Escalation.type)
        ).all()
    )
    has_mentor = exists().where(Mentorship.mentee_id == User.id, Mentorship.status == MentorshipStatus.ACTIVE)
    return OverviewOut(
        mentors=count(UserRole.MENTOR),
        mentees=count(UserRole.MENTEE),
        verified_users=count(UserRole.MENTOR, AccountStatus.VERIFIED) + count(UserRole.MENTEE, AccountStatus.VERIFIED),
        under_review=count(status=AccountStatus.UNDER_REVIEW),
        open_stalled=open_by_type.get(EscalationType.STALLED, 0),
        open_conflicts=open_by_type.get(EscalationType.CONFLICT, 0),
        active_mentorships=session.scalar(
            select(func.count()).select_from(Mentorship).where(Mentorship.status == MentorshipStatus.ACTIVE)
        ),
        mentees_without_mentor=session.scalar(
            select(func.count())
            .select_from(User)
            .where(User.role == UserRole.MENTEE, User.status == AccountStatus.VERIFIED, ~has_mentor)
        ),
    )
