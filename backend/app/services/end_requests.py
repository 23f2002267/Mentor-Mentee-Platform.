"""Ending a mentorship (S2-5, US-05, US-10), following the frontend's dummy store.

- Either side of an ACTIVE mentorship asks to end it, with a reason and exit feedback. One PENDING request per
  mentorship (R-15), and none while an admin is already reviewing a conflict about it.
- A mentee's request gives the mentor 5 days to answer; a mentor's request has no deadline (R-10).
- The other side confirms (the mentorship ends) or disputes (a CONFLICT goes to the admins); the person who asked
  can withdraw while it is PENDING.
- A mentee's request left unanswered past its deadline is auto-escalated by the hourly job (escalate_expired).
"""

import uuid
from datetime import datetime, timedelta

from sqlalchemy import or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models import EndRequest, Escalation, Mentorship, MentorshipSession, User
from app.models.common import utcnow
from app.models.enums import (
    EndReason,
    EndRequestStatus,
    EscalationStatus,
    EscalationType,
    EscalationWants,
    MentorshipStatus,
    SessionStatus,
)
from app.reference import END_REASON_LABELS
from app.schemas.mentorship import EndRequestOut
from app.services.matching import queue_for_manual_matching
from app.services.mentorship_requests import lock_people
from app.services.notifications import notify, notify_admins

END_CONFIRM_DAYS = 5  # END_CONFIRM_DAYS in the frontend's enums.js


def end_request_out(item: EndRequest) -> EndRequestOut:
    return EndRequestOut.model_validate(item, from_attributes=True)


def _home(mentorship: Mentorship, user_id: uuid.UUID) -> str:
    return "/mentee/dashboard" if user_id == mentorship.mentee_id else "/mentor/dashboard"


def _page(mentorship: Mentorship, user_id: uuid.UUID, request_id: uuid.UUID) -> str:
    side = "mentee" if user_id == mentorship.mentee_id else "mentor"
    return f"/{side}/end-mentorship/{request_id}"


def _other_side(mentorship: Mentorship, user_id: uuid.UUID) -> uuid.UUID:
    return mentorship.mentor_id if user_id == mentorship.mentee_id else mentorship.mentee_id


def list_for(session: Session, user: User) -> list[EndRequest]:
    """Every end request of the user's mentorships, newest first."""
    return list(
        session.scalars(
            select(EndRequest)
            .join(Mentorship)
            .where(or_(Mentorship.mentee_id == user.id, Mentorship.mentor_id == user.id))
            .order_by(EndRequest.requested_at.desc())
        )
    )


def get_for(session: Session, user: User, request_id: uuid.UUID) -> EndRequest:
    item = session.get(EndRequest, request_id)
    if item is None or user.id not in (item.mentorship.mentee_id, item.mentorship.mentor_id):
        raise AppError(404, "NOT_FOUND", "End request not found.")
    return item


def _locked_mentorship(session: Session, mentorship_id: uuid.UUID) -> Mentorship | None:
    people = session.execute(select(Mentorship.mentee_id, Mentorship.mentor_id).where(Mentorship.id == mentorship_id)).first()
    if people is None:
        return None
    lock_people(session, people.mentee_id, people.mentor_id)  # same lock order as matching (V-22)
    return session.get(Mentorship, mentorship_id, with_for_update=True, populate_existing=True)


def open_conflict(session: Session, mentorship_id: uuid.UUID) -> Escalation | None:
    return session.scalar(
        select(Escalation).where(
            Escalation.mentorship_id == mentorship_id,
            Escalation.type == EscalationType.CONFLICT,
            Escalation.status == EscalationStatus.OPEN,
        )
    )


def create(session: Session, user: User, mentorship_id: uuid.UUID, reason: EndReason, exit_feedback: str) -> EndRequest:
    mentorship = _locked_mentorship(session, mentorship_id)
    if mentorship is None or user.id not in (mentorship.mentee_id, mentorship.mentor_id):
        raise AppError(404, "NOT_FOUND", "Mentorship not found.")
    if mentorship.status != MentorshipStatus.ACTIVE:
        raise AppError(409, "MENTORSHIP_NOT_ACTIVE", "Only an active mentorship can be ended.")
    pending = session.scalar(
        select(EndRequest.id).where(EndRequest.mentorship_id == mentorship.id, EndRequest.status == EndRequestStatus.PENDING)
    )
    if pending is not None:
        raise AppError(409, "END_REQUEST_EXISTS", "There is already a request to end this mentorship.")
    if open_conflict(session, mentorship.id) is not None:
        raise AppError(409, "CONFLICT_OPEN", "An admin is already reviewing the end of this mentorship.")

    by_mentee = user.id == mentorship.mentee_id
    now = utcnow()
    item = EndRequest(
        mentorship=mentorship,
        initiated_by=user.id,
        reason=reason,
        exit_feedback=exit_feedback,
        requested_at=now,
        confirm_deadline=now + timedelta(days=END_CONFIRM_DAYS) if by_mentee else None,
    )
    session.add(item)
    session.flush()
    other = _other_side(mentorship, user.id)
    if by_mentee:
        text = f"{user.full_name} asked to end your mentorship. Please respond within {END_CONFIRM_DAYS} days."
    else:
        text = f"{user.full_name} wants to end your mentorship. Please confirm."
    notify(session, other, text, _page(mentorship, other, item.id))
    try:
        session.commit()
    except IntegrityError as exc:  # another request for this mentorship arrived at the same moment (R-15)
        session.rollback()
        raise AppError(409, "END_REQUEST_EXISTS", "There is already a request to end this mentorship.") from exc
    return item


def _pending(session: Session, user: User, request_id: uuid.UUID) -> EndRequest:
    mentorship_id = session.scalar(select(EndRequest.mentorship_id).where(EndRequest.id == request_id))
    mentorship = _locked_mentorship(session, mentorship_id) if mentorship_id is not None else None
    item = session.get(EndRequest, request_id, with_for_update=True, populate_existing=True)
    if item is None or mentorship is None or user.id not in (mentorship.mentee_id, mentorship.mentor_id):
        raise AppError(404, "NOT_FOUND", "End request not found.")
    if item.status != EndRequestStatus.PENDING:
        raise AppError(409, "END_REQUEST_CLOSED", "This request has already been answered or withdrawn.")
    return item


def withdraw(session: Session, user: User, request_id: uuid.UUID) -> EndRequest:
    item = _pending(session, user, request_id)
    if item.initiated_by != user.id:
        raise AppError(403, "NOT_ALLOWED", "Only the person who asked can withdraw this request.")
    item.status = EndRequestStatus.WITHDRAWN
    other = _other_side(item.mentorship, user.id)
    notify(session, other, f"{user.full_name} withdrew their request to end your mentorship.", _home(item.mentorship, other))
    session.commit()
    return item


def _answer(session: Session, user: User, request_id: uuid.UUID) -> EndRequest:
    item = _pending(session, user, request_id)
    if item.initiated_by == user.id:
        raise AppError(403, "NOT_ALLOWED", "The other person answers this request.")
    return item


def end_mentorship(session: Session, mentorship: Mentorship, now: datetime) -> None:
    """Close an ACTIVE mentorship: its sessions still ahead are cancelled (past ones can still be logged), and a
    mentee whose need is "Other" goes back to the manual-matching queue."""
    mentorship.status = MentorshipStatus.ENDED
    mentorship.ended_at = now
    session.execute(
        update(MentorshipSession)
        .where(
            MentorshipSession.mentorship_id == mentorship.id,
            MentorshipSession.status == SessionStatus.SCHEDULED,
            MentorshipSession.scheduled_at > now,
        )
        .values(status=SessionStatus.CANCELLED)
        .execution_options(synchronize_session="fetch")
    )
    session.flush()
    queue_for_manual_matching(session, mentorship.mentee)


def confirm(session: Session, user: User, request_id: uuid.UUID, feedback: str) -> EndRequest:
    item = _answer(session, user, request_id)
    now = utcnow()
    item.status = EndRequestStatus.CONFIRMED
    item.confirmed_at = now
    item.response_feedback = feedback
    end_mentorship(session, item.mentorship, now)
    notify(session, item.initiated_by, f"{user.full_name} confirmed the end of your mentorship.", _home(item.mentorship, item.initiated_by))
    session.commit()
    return item


def raise_conflict(session: Session, item: EndRequest, author_id: uuid.UUID, message: str) -> Escalation:
    """Send an end request to the admins as a CONFLICT (R-11). Doesn't commit."""
    mentorship = item.mentorship
    escalation = Escalation(
        type=EscalationType.CONFLICT,
        mentee_id=mentorship.mentee_id,
        mentorship_id=mentorship.id,
        end_request_id=item.id,
        author_id=author_id,
        reason=END_REASON_LABELS[item.reason],
        wants=EscalationWants.COMPLETION if item.reason == EndReason.GOALS_COMPLETED else EscalationWants.CANCELLATION,
        message=message,
    )
    session.add(escalation)
    notify_admins(
        session,
        f"Mentorship conflict: {mentorship.mentee.user.full_name} / {mentorship.mentor.user.full_name}.",
        "/admin/escalations?tab=conflicts",
    )
    return escalation


def dispute(session: Session, user: User, request_id: uuid.UUID, feedback: str) -> EndRequest:
    item = _answer(session, user, request_id)
    item.status = EndRequestStatus.DISPUTED
    item.response_feedback = feedback
    raise_conflict(session, item, user.id, feedback)
    notify(
        session,
        item.initiated_by,
        f"{user.full_name} disputed your request to end the mentorship. An admin will review it.",
        _home(item.mentorship, item.initiated_by),
    )
    session.commit()
    return item


def escalate_expired(session: Session, now: datetime | None = None) -> int:
    """Send mentee requests the mentor left unanswered past the deadline to the admins. Run hourly (S2-6)."""
    now = now or utcnow()
    expired = session.scalars(
        select(EndRequest)
        .where(EndRequest.status == EndRequestStatus.PENDING, EndRequest.confirm_deadline < now)
        .with_for_update(skip_locked=True)  # a request someone is answering right now is left for the next run
    ).all()
    for item in expired:
        item.status = EndRequestStatus.AUTO_ESCALATED
        raise_conflict(session, item, item.initiated_by, item.exit_feedback)
    session.commit()
    return len(expired)
