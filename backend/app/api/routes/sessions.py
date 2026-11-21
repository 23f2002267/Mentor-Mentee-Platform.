"""Mentoring sessions, feedback and meeting logs (S2-1 to S2-3, built ahead of plan)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import Db, VerifiedMentee, VerifiedMentor, require_verified_role
from app.api.openapi import errors
from app.models import User
from app.models.enums import UserRole
from app.schemas.sessions import FeedbackIn, LogIn, SessionIn, SessionOut
from app.services import sessions

router = APIRouter(prefix="/sessions", tags=["Sessions"])

MenteeOrMentor = Annotated[User, Depends(require_verified_role(UserRole.MENTEE, UserRole.MENTOR))]


@router.get("", response_model=list[SessionOut], summary="My sessions")
def list_sessions(user: MenteeOrMentor, db: Db) -> list[SessionOut]:
    """All sessions of the user's mentorships, ended ones included, in time order. SCHEDULED ones are the
    "Upcoming" tab and COMPLETED ones the "History" tab."""
    return [sessions.session_out(item) for item in sessions.list_for(db, user)]


@router.post("", status_code=201, response_model=SessionOut, summary="Schedule a session (mentors)", openapi_extra=errors(NOT_FOUND=404, MENTORSHIP_NOT_ACTIVE=409, MENTEE_UNAVAILABLE=409, TOO_MANY_SESSIONS=409, SESSION_IN_PAST=422))
def create_session(body: SessionIn, mentor: VerifiedMentor, db: Db) -> SessionOut:
    """Only in the mentor's own active mentorship, and only in the future. The mentee is notified."""
    return sessions.session_out(sessions.create(db, mentor, body))


@router.post("/{session_id}/feedback", response_model=SessionOut, summary="Give feedback on a session (mentees)", openapi_extra=errors(NOT_FOUND=404, SESSION_NOT_COMPLETED=409, SESSION_NOT_STARTED=409, FEEDBACK_EXISTS=409))
def give_feedback(session_id: uuid.UUID, body: FeedbackIn, mentee: VerifiedMentee, db: Db) -> SessionOut:
    """Once per session, after it has taken place. A sentiment and a comment; no numeric rating."""
    return sessions.session_out(sessions.add_feedback(db, mentee, session_id, body))


@router.post("/{session_id}/log", response_model=SessionOut, summary="Log a meeting (mentors)", openapi_extra=errors(NOT_FOUND=404, SESSION_CANCELLED=409, LOG_EXISTS=409))
def log_meeting(session_id: uuid.UUID, body: LogIn, mentor: VerifiedMentor, db: Db) -> SessionOut:
    """Once per session; marks it COMPLETED and asks the mentee for feedback. Allowed at any time (D-08)."""
    return sessions.session_out(sessions.add_log(db, mentor, session_id, body))
