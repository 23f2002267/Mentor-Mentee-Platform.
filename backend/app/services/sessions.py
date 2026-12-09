"""Mentoring sessions, mentee feedback and mentor meeting logs (S2-1 to S2-3), and the admin's feedback view (S2-4).

Rules, matching the frontend's dummy store:
- Only the mentor of an ACTIVE mentorship with a mentee who can still log in schedules sessions, only in the
  future, and at most MAX_UPCOMING_SESSIONS ahead (V-27, V-28).
- The mentor logs a meeting once; logging marks the session COMPLETED. Allowed at any time (D-08).
- The mentee gives feedback once, after the session is COMPLETED and its start time has passed (V-26). No
  numeric ratings anywhere.
"""

import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.errors import AppError
from app.models import EndRequest, Escalation, MenteeProfile, MentorProfile, Mentorship, MentorshipSession, SessionFeedback, SessionLog, User
from app.models.common import utcnow
from app.models.enums import AccountStatus, MentorshipStatus, SessionStatus
from app.reference import END_REASON_LABELS, LOG_CATEGORY_LABELS, SENTIMENT_LABELS
from app.schemas.mentorship import FeedbackEntryOut, FeedbackIn, FeedbackOut, LogIn, LogOut, SessionIn, SessionOut
from app.services.notifications import notify

# Each scheduled session notifies the mentee, so this caps how many a mentor can queue up at once (V-28).
MAX_UPCOMING_SESSIONS = 10

# Loaded up front, so a list costs the same few queries however many sessions it holds (V-25).
_PEOPLE = (
    selectinload(Mentorship.mentee).selectinload(MenteeProfile.user),
    selectinload(Mentorship.mentor).selectinload(MentorProfile.user),
)
_NOTES = (selectinload(MentorshipSession.feedback), selectinload(MentorshipSession.log))


def session_out(item: MentorshipSession) -> SessionOut:
    mentorship = item.mentorship
    return SessionOut(
        id=item.id,
        mentorship_id=item.mentorship_id,
        topic=item.topic,
        scheduled_at=item.scheduled_at,
        duration_mins=item.duration_mins,
        meeting_link=item.meeting_link,
        agenda=item.agenda or "",
        status=item.status,
        mentee_id=mentorship.mentee_id,
        mentee_name=mentorship.mentee.user.full_name,
        mentor_id=mentorship.mentor_id,
        mentor_name=mentorship.mentor.user.full_name,
        feedback=FeedbackOut.model_validate(item.feedback, from_attributes=True) if item.feedback else None,
        mentor_log=LogOut.model_validate(item.log, from_attributes=True) if item.log else None,
    )


def list_for(session: Session, user: User) -> list[MentorshipSession]:
    """Every session of every mentorship the user is in, ended ones included, in time order."""
    return list(
        session.scalars(
            select(MentorshipSession)
            .join(Mentorship)
            .where(or_(Mentorship.mentee_id == user.id, Mentorship.mentor_id == user.id))
            .order_by(MentorshipSession.scheduled_at)
            .options(*_NOTES, selectinload(MentorshipSession.mentorship).options(*_PEOPLE))
        )
    )


def create(session: Session, mentor_user: User, data: SessionIn) -> MentorshipSession:
    # Locked, so two requests at the same moment can't both slip under the upcoming-session cap.
    mentorship = session.get(Mentorship, data.mentorship_id, with_for_update=True, populate_existing=True)
    if mentorship is None or mentorship.mentor_id != mentor_user.id:
        raise AppError(404, "NOT_FOUND", "Mentorship not found.")
    if mentorship.status != MentorshipStatus.ACTIVE:
        raise AppError(409, "MENTORSHIP_NOT_ACTIVE", "Sessions can only be scheduled in an active mentorship.")
    if mentorship.mentee.user.status != AccountStatus.VERIFIED:
        raise AppError(409, "MENTEE_UNAVAILABLE", "This mentee's account is no longer active.")
    now = utcnow()
    if data.scheduled_at <= now:
        raise AppError(422, "SESSION_IN_PAST", "Choose a time in the future.")
    upcoming = session.scalar(
        select(func.count())
        .select_from(MentorshipSession)
        .where(
            MentorshipSession.mentorship_id == mentorship.id,
            MentorshipSession.status == SessionStatus.SCHEDULED,
            MentorshipSession.scheduled_at > now,
        )
    )
    if upcoming >= MAX_UPCOMING_SESSIONS:
        raise AppError(
            409, "TOO_MANY_SESSIONS", f"A mentorship can have at most {MAX_UPCOMING_SESSIONS} upcoming sessions at a time."
        )
    item = MentorshipSession(
        mentorship=mentorship,
        topic=data.topic,
        scheduled_at=data.scheduled_at,
        meeting_link=data.meeting_link,
        agenda=data.agenda or None,
        duration_mins=data.duration_mins,
    )
    session.add(item)
    notify(session, mentorship.mentee_id, f'{mentor_user.full_name} scheduled "{data.topic}".', "/mentee/sessions")
    session.commit()
    return item


def _own_session(session: Session, session_id: uuid.UUID, user: User, side: str) -> MentorshipSession:
    # Locked and read fresh, so two submissions at the same moment can't both pass the "only once" check.
    item = session.scalar(
        select(MentorshipSession)
        .where(MentorshipSession.id == session_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if item is None or getattr(item.mentorship, side) != user.id:
        raise AppError(404, "NOT_FOUND", "Session not found.")
    return item


def _commit_once(session: Session, code: str, message: str) -> None:
    try:
        session.commit()
    except IntegrityError as exc:  # the one-per-session database rule caught a duplicate
        session.rollback()
        raise AppError(409, code, message) from exc


def add_feedback(session: Session, mentee_user: User, session_id: uuid.UUID, data: FeedbackIn) -> MentorshipSession:
    item = _own_session(session, session_id, mentee_user, "mentee_id")
    if item.status != SessionStatus.COMPLETED:
        raise AppError(409, "SESSION_NOT_COMPLETED", "You can give feedback once the session has taken place.")
    if item.scheduled_at > utcnow():  # logged early, which D-08 allows, but the meeting hasn't happened yet
        raise AppError(409, "SESSION_NOT_STARTED", "You can give feedback once the session's start time has passed.")
    if item.feedback is not None:
        raise AppError(409, "FEEDBACK_EXISTS", "You have already given feedback on this session.")
    item.feedback = SessionFeedback(sentiment=data.sentiment, comment=data.comment)
    notify(session, item.mentorship.mentor_id, f'{mentee_user.full_name} left feedback on "{item.topic}".', "/mentor/sessions")
    _commit_once(session, "FEEDBACK_EXISTS", "You have already given feedback on this session.")
    return item


def add_log(session: Session, mentor_user: User, session_id: uuid.UUID, data: LogIn) -> MentorshipSession:
    item = _own_session(session, session_id, mentor_user, "mentor_id")
    if item.log is not None:
        raise AppError(409, "LOG_EXISTS", "This meeting has already been logged.")
    if item.status == SessionStatus.CANCELLED:
        raise AppError(409, "SESSION_CANCELLED", "A cancelled session can't be logged.")
    item.log = SessionLog(meeting_number=data.meeting_number, category=data.category, notes=data.notes)
    item.status = SessionStatus.COMPLETED
    notify(session, item.mentorship.mentee_id, f'Your mentor logged "{item.topic}". Tell us how it went.', "/mentee/sessions")
    _commit_once(session, "LOG_EXISTS", "This meeting has already been logged.")
    return item


def feedback_entries(session: Session, user: User) -> list[FeedbackEntryOut]:
    """Written feedback from both sides of a person's mentorships, newest first (US-13, S2-4).

    Covers session feedback, meeting logs and end-of-mentorship feedback.
    """
    mentorships = session.scalars(
        select(Mentorship).where(
            or_(Mentorship.mentee_id == user.id, Mentorship.mentor_id == user.id),
            Mentorship.status.in_([MentorshipStatus.ACTIVE, MentorshipStatus.ENDED]),
        )
        .options(*_PEOPLE, selectinload(Mentorship.sessions).options(*_NOTES))
    ).all()
    entries = []
    for mentorship in mentorships:
        mentee, mentor = mentorship.mentee.user, mentorship.mentor.user
        for item in mentorship.sessions:
            if item.feedback:
                entries.append(FeedbackEntryOut(
                    id=f"{item.id}-feedback", author_id=mentee.id, author_name=mentee.full_name, author_role=mentee.role,
                    text=item.feedback.comment, at=item.feedback.submitted_at,
                    context=f"Session feedback on {item.topic}", label=SENTIMENT_LABELS[item.feedback.sentiment],
                ))
            if item.log:
                entries.append(FeedbackEntryOut(
                    id=f"{item.id}-log", author_id=mentor.id, author_name=mentor.full_name, author_role=mentor.role,
                    text=item.log.notes, at=item.log.submitted_at,
                    context=f"Meeting log for {item.topic}", label=LOG_CATEGORY_LABELS[item.log.category],
                ))

    # End-of-mentorship feedback: the request's exit feedback and the other side's answer (S2-5).
    people = {m.id: (m.mentee.user, m.mentor.user) for m in mentorships}
    requests = session.scalars(select(EndRequest).where(EndRequest.mentorship_id.in_(people))).all()
    disputed = set(  # answered with a dispute: a conflict raised by the other side, not the one who asked
        session.scalars(
            select(Escalation.end_request_id)
            .join(EndRequest, Escalation.end_request_id == EndRequest.id)
            .where(EndRequest.mentorship_id.in_(people), Escalation.author_id != EndRequest.initiated_by)
        )
    )
    for request in requests:
        mentee, mentor = people[request.mentorship_id]
        asked, answered = (mentee, mentor) if request.initiated_by == mentee.id else (mentor, mentee)
        entries.append(FeedbackEntryOut(
            id=f"{request.id}-exit", author_id=asked.id, author_name=asked.full_name, author_role=asked.role,
            text=request.exit_feedback, at=request.requested_at,
            context="Request to end mentorship", label=END_REASON_LABELS[request.reason],
        ))
        if request.response_feedback:
            entries.append(FeedbackEntryOut(
                id=f"{request.id}-response", author_id=answered.id, author_name=answered.full_name,
                author_role=answered.role, text=request.response_feedback,
                at=request.confirmed_at or request.requested_at, context="Response to end request",
                label="Disputed" if request.id in disputed else "Confirmed",
            ))
    return sorted(entries, key=lambda entry: entry.at, reverse=True)
