"""Mentor requests (S1-8): a mentee asks, the mentor accepts or declines, and the mentee can withdraw.

Rules, matching the frontend's dummy store:
- A mentee with an active mentor can't send requests. At most 3 open requests, never two to the same mentor (R-02).
- Only verified mentors with a free slot can be asked, and a full mentor can't accept (R-05).
- Accepting (R-04) makes the mentorship ACTIVE, withdraws the mentee's other open requests, closes their open
  stalled request, and, if the mentor is now full, declines the mentor's remaining requests and tells those mentees.
"""

import uuid

from fastapi import Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models import Escalation, MenteeProfile, MentorProfile, Mentorship, User
from app.models.common import utcnow
from app.models.enums import AccountStatus, EscalationStatus, EscalationType, MentorshipStatus, UserRole
from app.schemas.matching import ContactOut, MatchOut, RequestOut
from app.services.matching import active_count, mentee_card, mentor_card
from app.services.escalations import open_stalled_request
from app.services.notifications import notify, notify_admins

MAX_OPEN_REQUESTS = 3


def request_out(session: Session, request: Request, mentorship: Mentorship) -> RequestOut:
    return RequestOut(
        id=mentorship.id,
        status=mentorship.status,
        message=mentorship.message or "",
        requested_at=mentorship.requested_at,
        responded_at=mentorship.responded_at,
        mentee=mentee_card(request, mentorship.mentee),
        mentor=mentor_card(request, mentorship.mentor, active_count(session, mentorship.mentor_id), None),
    )


def _requests_of(session: Session, column, user_id: uuid.UUID) -> list[Mentorship]:
    return list(
        session.scalars(
            select(Mentorship)
            .where(column == user_id, Mentorship.status == MentorshipStatus.REQUESTED)
            .order_by(Mentorship.requested_at)
        )
    )


def _has_active(session: Session, mentee_id: uuid.UUID) -> bool:
    return session.scalar(
        select(Mentorship.id).where(Mentorship.mentee_id == mentee_id, Mentorship.status == MentorshipStatus.ACTIVE)
    ) is not None


def list_requests(session: Session, user: User) -> list[Mentorship]:
    """A mentee's open requests, or the open requests a mentor has received."""
    column = Mentorship.mentor_id if user.role == UserRole.MENTOR else Mentorship.mentee_id
    return _requests_of(session, column, user.id)


def send(session: Session, mentee_user: User, mentor_id: uuid.UUID, message: str) -> Mentorship:
    # Lock the mentee's row, so two requests sent at the same moment are checked one after the other
    # and can't get past the limit of 3 together (V-17).
    session.scalar(select(MenteeProfile).where(MenteeProfile.user_id == mentee_user.id).with_for_update())
    if _has_active(session, mentee_user.id):
        raise AppError(409, "ALREADY_MATCHED", "You already have an active mentor.")
    mentor = session.get(MentorProfile, mentor_id)
    if mentor is None or mentor.user.status != AccountStatus.VERIFIED:
        raise AppError(404, "NOT_FOUND", "Mentor not found.")
    open_requests = _requests_of(session, Mentorship.mentee_id, mentee_user.id)
    if any(r.mentor_id == mentor_id for r in open_requests):
        raise AppError(409, "ALREADY_REQUESTED", "You have already sent this mentor a request.")
    if len(open_requests) >= MAX_OPEN_REQUESTS:
        raise AppError(
            409, "TOO_MANY_REQUESTS", f"You can have up to {MAX_OPEN_REQUESTS} open requests. Withdraw one to send another."
        )
    if active_count(session, mentor_id) >= mentor.capacity:
        raise AppError(409, "MENTOR_AT_CAPACITY", "This mentor has no free slots right now. Try another mentor.")

    mentorship = Mentorship(mentee=mentee_user.mentee_profile, mentor=mentor, status=MentorshipStatus.REQUESTED, message=message)
    session.add(mentorship)
    notify(session, mentor_id, f"{mentee_user.full_name} requested you as a mentor.", "/mentor/dashboard")
    try:
        session.commit()
    except IntegrityError as exc:  # the same request sent twice at the same moment
        session.rollback()
        raise AppError(409, "ALREADY_REQUESTED", "You have already sent this mentor a request.") from exc
    return mentorship


def lock_people(session: Session, mentee_id: uuid.UUID | None, mentor_id: uuid.UUID | None = None) -> None:
    """Lock the mentee's and then the mentor's profile row, before any request or escalation row.

    Matching changes rows belonging to both people, so every path takes the locks in this one order and two
    at the same moment wait for each other instead of deadlocking (V-22).
    """
    for model, user_id in ((MenteeProfile, mentee_id), (MentorProfile, mentor_id)):
        if user_id is not None:
            session.scalar(select(model).where(model.user_id == user_id).with_for_update().execution_options(populate_existing=True))


def _open_request(session: Session, request_id: uuid.UUID, owner_column, user: User) -> Mentorship:
    people = session.execute(select(Mentorship.mentee_id, Mentorship.mentor_id).where(Mentorship.id == request_id)).first()
    if people is not None:
        lock_people(session, people.mentee_id, people.mentor_id)
    # Lock the request and read it fresh, so a withdraw and an accept at the same moment can't both
    # succeed: the second one sees the first one's result (V-16).
    mentorship = session.scalar(
        select(Mentorship)
        .where(Mentorship.id == request_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if mentorship is None or getattr(mentorship, owner_column) != user.id:
        raise AppError(404, "NOT_FOUND", "Request not found.")
    if mentorship.status != MentorshipStatus.REQUESTED:
        raise AppError(409, "REQUEST_CLOSED", "This request has already been answered or withdrawn.")
    return mentorship


def withdraw(session: Session, mentee_user: User, request_id: uuid.UUID) -> Mentorship:
    mentorship = _open_request(session, request_id, "mentee_id", mentee_user)
    mentorship.status = MentorshipStatus.WITHDRAWN
    mentorship.responded_at = utcnow()
    session.commit()
    return mentorship


def activate(session: Session, mentorship: Mentorship, mentor_user: User, resolved_by: uuid.UUID) -> None:
    """Start a mentorship, after a mentor's accept or an admin's assignment (R-04). Doesn't commit.

    Withdraws the mentee's other open requests, closes their open stalled request, and, if the mentor is now
    full, declines the mentor's remaining requests and tells those mentees.
    """
    # Lock the mentor's row, so two activations at the same moment can't both use the last free slot.
    mentor = session.scalar(
        select(MentorProfile)
        .where(MentorProfile.user_id == mentor_user.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if mentor_user.status != AccountStatus.VERIFIED:
        raise AppError(409, "MENTOR_UNAVAILABLE", "This mentor's account is not active.")
    if active_count(session, mentor.user_id) >= mentor.capacity:
        raise AppError(409, "MENTOR_AT_CAPACITY", "This mentor is at capacity.")
    mentee_user = mentorship.mentee.user
    if mentee_user.status != AccountStatus.VERIFIED:
        raise AppError(409, "MENTEE_UNAVAILABLE", "This mentee's account is no longer active.")
    if _has_active(session, mentee_user.id):
        raise AppError(409, "MENTEE_ALREADY_MATCHED", "This mentee already has a mentor.")

    now = utcnow()
    for other in _requests_of(session, Mentorship.mentee_id, mentee_user.id):
        if other is not mentorship:  # a mentee has one mentor, so their other requests lapse
            other.status = MentorshipStatus.WITHDRAWN
            other.responded_at = now
    stalled = session.scalars(
        select(Escalation).where(
            Escalation.mentee_id == mentee_user.id,
            Escalation.type == EscalationType.STALLED,
            Escalation.status == EscalationStatus.OPEN,
        )
    )
    for escalation in stalled:
        escalation.status = EscalationStatus.RESOLVED
        escalation.resolved_by = resolved_by
        escalation.resolved_at = now
    mentorship.status = MentorshipStatus.ACTIVE
    mentorship.responded_at = mentorship.started_at = now
    session.flush()

    # A full mentor can't act on the rest, so free those mentees to try someone else.
    if active_count(session, mentor.user_id) >= mentor.capacity:
        for waiting in _requests_of(session, Mentorship.mentor_id, mentor_user.id):
            waiting.status = MentorshipStatus.DECLINED
            waiting.responded_at = now
            notify(session, waiting.mentee_id, f"{mentor_user.full_name} is no longer available. Try another mentor.", "/mentee/mentor")


def commit_match(session: Session) -> None:
    try:
        session.commit()
    except IntegrityError as exc:  # someone else matched this mentee at the same moment (R-01)
        session.rollback()
        raise AppError(409, "MENTEE_ALREADY_MATCHED", "This mentee already has a mentor.") from exc


def accept(session: Session, mentor_user: User, request_id: uuid.UUID) -> Mentorship:
    mentorship = _open_request(session, request_id, "mentor_id", mentor_user)
    try:
        activate(session, mentorship, mentor_user, resolved_by=mentor_user.id)
    except AppError as error:
        if error.code == "MENTOR_AT_CAPACITY":
            error.message = "You are at capacity. End a mentorship or opt in for an extra mentee first."
        raise
    notify(
        session,
        mentorship.mentee_id,
        f"{mentor_user.full_name} accepted your request. Contact details and chat are unlocked.",
        "/mentee/dashboard",
    )
    commit_match(session)
    return mentorship


def active_matches(session: Session, user: User) -> list[Mentorship]:
    """A mentee's active mentorship (at most one), or a mentor's active mentorships, oldest first."""
    column = Mentorship.mentor_id if user.role == UserRole.MENTOR else Mentorship.mentee_id
    return list(
        session.scalars(
            select(Mentorship)
            .where(column == user.id, Mentorship.status == MentorshipStatus.ACTIVE)
            .order_by(Mentorship.started_at)
        )
    )


def ask_admin(session: Session, mentee_user: User, topic: str, message: str) -> Escalation:
    """"Ask Admin for Mentor": only with no mentor, no open requests and nothing already waiting (R-09)."""
    session.scalar(select(MenteeProfile).where(MenteeProfile.user_id == mentee_user.id).with_for_update())
    if _has_active(session, mentee_user.id):
        raise AppError(409, "ALREADY_MATCHED", "You already have an active mentor.")
    if _requests_of(session, Mentorship.mentee_id, mentee_user.id):
        raise AppError(409, "OPEN_REQUESTS_EXIST", "Withdraw your open requests before asking an admin.")
    if open_stalled_request(session, mentee_user.id) is not None:
        raise AppError(409, "ALREADY_WAITING", "Your request is already with the admin team.")
    escalation = Escalation(
        type=EscalationType.STALLED,
        mentee=mentee_user.mentee_profile,
        author=mentee_user,
        requested_topic=topic,
        reason="Mentee asked admin for a mentor",
        message=message,
    )
    session.add(escalation)
    notify_admins(session, f"{mentee_user.full_name} asked for a mentor to be assigned.", "/admin/escalations")
    session.commit()
    return escalation


def decline(session: Session, mentor_user: User, request_id: uuid.UUID) -> Mentorship:
    mentorship = _open_request(session, request_id, "mentor_id", mentor_user)
    mentorship.status = MentorshipStatus.DECLINED
    mentorship.responded_at = utcnow()
    mentee_name = mentorship.mentee.user.full_name
    notify(session, mentorship.mentee_id, f"{mentor_user.full_name} declined your request. Try another mentor.", "/mentee/mentor")
    notify_admins(session, f"{mentor_user.full_name} rejected {mentee_name}'s mentoring request.", "/admin/mentees")
    session.commit()
    return mentorship


def match_out(session: Session, request: Request, mentorship: Mentorship, viewer: User) -> MatchOut:
    """An active match, with the other person's contact details (US-04, S1-9)."""
    mentee, mentor = mentorship.mentee, mentorship.mentor
    if viewer.role == UserRole.MENTEE:
        contact = ContactOut(email=mentor.user.email, profile_url=mentor.profile_url)
    else:
        contact = ContactOut(email=mentee.user.email, roll_number=mentee.roll_number)
    return MatchOut(
        id=mentorship.id,
        started_at=mentorship.started_at,
        assigned_by_admin=mentorship.assigned_by is not None,
        mentee=mentee_card(request, mentee),
        mentor=mentor_card(request, mentor, active_count(session, mentorship.mentor_id), None),
        contact=contact,
    )
