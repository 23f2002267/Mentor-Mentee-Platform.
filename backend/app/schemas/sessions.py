"""Mentoring sessions, mentee feedback and mentor meeting logs (S2-1 to S2-3, built ahead of plan).

Field names follow the frontend's dummy store: a session carries `feedback` (from the mentee) and
`mentor_log` (from the mentor). Neither has a numeric rating.
"""

import uuid
from datetime import datetime
from typing import Annotated

from pydantic import AwareDatetime, BaseModel, Field, StringConstraints

from app.models.enums import MentorLogCategory, Sentiment, SessionStatus
from app.schemas.common import HttpUrl

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class SessionIn(BaseModel):
    mentorship_id: uuid.UUID
    topic: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
    scheduled_at: AwareDatetime = Field(description="Must be in the future and include a time zone, e.g. 2026-11-20T12:30:00Z")
    meeting_link: HttpUrl
    agenda: Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)] = ""


class FeedbackIn(BaseModel):
    sentiment: Sentiment
    comment: Text


class LogIn(BaseModel):
    meeting_number: int = Field(ge=1, le=1000)
    category: MentorLogCategory
    notes: Text


class FeedbackOut(BaseModel):
    sentiment: Sentiment
    comment: str
    submitted_at: datetime


class LogOut(BaseModel):
    meeting_number: int
    category: MentorLogCategory
    notes: str
    submitted_at: datetime


class SessionOut(BaseModel):
    id: uuid.UUID
    mentorship_id: uuid.UUID
    topic: str
    scheduled_at: datetime
    duration_mins: int
    meeting_link: str
    agenda: str
    status: SessionStatus
    mentee_id: uuid.UUID
    mentee_name: str
    mentor_id: uuid.UUID
    mentor_name: str
    feedback: FeedbackOut | None
    mentor_log: LogOut | None


class FeedbackEntryOut(BaseModel):
    """One piece of written feedback, for the admin's view of a person (US-13). Mirrors feedbackForUser in the
    frontend's dummy store."""

    id: str
    author_id: uuid.UUID
    author_name: str
    author_role: str
    text: str
    at: datetime
    context: str
    label: str
