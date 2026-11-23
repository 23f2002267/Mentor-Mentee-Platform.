"""Extra capacity (S2-8, US-09): asking a full mentor to take one more mentee.

- An admin sends the prompt, only when no verified mentor has a free slot, and to a verified mentor who is full.
  One open prompt per mentor.
- The mentor opts in (capacity goes up by 1 at once) or declines. Admin approval of the opt-in is still an open
  decision (X-12), so none is asked for, as on the frontend.
"""

import uuid

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models import CapacityRequest, MentorProfile, Mentorship, User
from app.models.common import utcnow
from app.models.enums import AccountStatus, CapacityRequestStatus, MentorshipStatus, UserRole
from app.services.matching import active_count
from app.services.mentorship_requests import lock_people
from app.services.notifications import notify, notify_admins


def a_mentor_has_room(session: Session) -> bool:
    active = (
        select(func.count())
        .where(Mentorship.mentor_id == MentorProfile.user_id, Mentorship.status == MentorshipStatus.ACTIVE)
        .correlate(MentorProfile)
        .scalar_subquery()
    )
    return session.scalar(
        select(MentorProfile.user_id).join(User).where(User.status == AccountStatus.VERIFIED, active < MentorProfile.capacity).limit(1)
    ) is not None


def _pending(session: Session, mentor_id: uuid.UUID) -> CapacityRequest | None:
    return session.scalar(
        select(CapacityRequest)
        .where(CapacityRequest.mentor_id == mentor_id, CapacityRequest.status == CapacityRequestStatus.PENDING)
        .with_for_update()
    )


def prompt(session: Session, admin: User, mentor_id: uuid.UUID) -> CapacityRequest:
    lock_people(session, None, mentor_id)
    mentor_user = session.get(User, mentor_id)
    if mentor_user is None or mentor_user.role != UserRole.MENTOR:
        raise AppError(404, "NOT_FOUND", "Mentor not found.")
    if mentor_user.status != AccountStatus.VERIFIED:
        raise AppError(409, "MENTOR_UNAVAILABLE", "This mentor's account is not active.")
    if active_count(session, mentor_id) < mentor_user.mentor_profile.capacity:
        raise AppError(409, "MENTOR_HAS_ROOM", "This mentor can already take another mentee.")
    if a_mentor_has_room(session):
        raise AppError(409, "MENTORS_AVAILABLE", "Some mentors still have room, so no extra capacity is needed yet.")
    if _pending(session, mentor_id) is not None:
        raise AppError(409, "CAPACITY_REQUEST_EXISTS", "This mentor already has a request waiting for an answer.")
    item = CapacityRequest(mentor_id=mentor_id, requested_by=admin.id)
    session.add(item)
    notify(session, mentor_id, "All mentors are full. Could you take one more mentee?", "/mentor/dashboard")
    try:
        session.commit()
    except IntegrityError as exc:  # a second prompt for the same mentor at the same moment
        session.rollback()
        raise AppError(409, "CAPACITY_REQUEST_EXISTS", "This mentor already has a request waiting for an answer.") from exc
    return item


def answer(session: Session, mentor_user: User, accept: bool) -> CapacityRequest:
    lock_people(session, None, mentor_user.id)
    item = _pending(session, mentor_user.id)
    if item is None:
        raise AppError(404, "NO_CAPACITY_REQUEST", "There is no request to take an extra mentee.")
    item.status = CapacityRequestStatus.ACCEPTED if accept else CapacityRequestStatus.DECLINED
    item.responded_at = utcnow()
    if accept:
        mentor_user.mentor_profile.capacity += 1
        notify_admins(session, f"{mentor_user.full_name} opted in to take one more mentee.", "/admin/mentors")
    else:
        notify_admins(session, f"{mentor_user.full_name} can't take an extra mentee right now.", "/admin/mentors")
    session.commit()
    session.expire(mentor_user.mentor_profile, ["pending_capacity_request"])  # answered, so the prompt is gone
    return item
