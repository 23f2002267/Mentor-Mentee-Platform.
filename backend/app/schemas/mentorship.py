"""What happens inside a mentorship: sessions with mentee feedback and mentor meeting logs (S2-1 to S2-3, built ahead
of plan), chat (S2-9) and ending it (S2-5).

Field names follow the frontend's dummy store: a session carries `feedback` (from the mentee) and `mentor_log` (from
the mentor), with no numeric rating; chat messages have `text` and `read`.
"""

import uuid
from datetime import datetime

from pydantic import AwareDatetime, BaseModel, Field

from app.models.enums import EndReason, EndRequestStatus, MentorLogCategory, MentorshipStatus, Sentiment, SessionStatus
from app.schemas.common import HttpUrl, trimmed

MAX_SESSION_MINUTES = 480  # 8 hours

Text = trimmed(2000)


# ---------- Sessions, feedback and meeting logs ----------


class SessionIn(BaseModel):
    mentorship_id: uuid.UUID
    topic: trimmed(150)
    scheduled_at: AwareDatetime = Field(description="Must be in the future and include a time zone, e.g. 2026-11-20T12:30:00Z")
    meeting_link: HttpUrl
    agenda: trimmed(2000, min_length=None) = ""
    duration_mins: int = Field(default=60, ge=1, le=MAX_SESSION_MINUTES, description="Length in minutes, 1 to 480. Defaults to 60.")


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


# ---------- Chat ----------


class MessageIn(BaseModel):
    text: trimmed(1000)


class MessageOut(BaseModel):
    id: uuid.UUID
    mentorship_id: uuid.UUID
    sender_id: uuid.UUID
    text: str
    created_at: datetime
    read: bool  # whether the other person has read it


class ConversationOut(BaseModel):
    mentorship_id: uuid.UUID
    status: MentorshipStatus  # ACTIVE: open; ENDED: earlier messages, read only (R-12)
    partner_id: uuid.UUID
    partner_name: str
    partner_photo: str | None
    unread: int
    last_message: MessageOut | None


# ---------- Ending a mentorship ----------


class EndRequestIn(BaseModel):
    mentorship_id: uuid.UUID
    reason: EndReason
    exit_feedback: Text


class EndResponseIn(BaseModel):
    feedback: Text


class EndRequestOut(BaseModel):
    id: uuid.UUID
    mentorship_id: uuid.UUID
    initiated_by: uuid.UUID
    reason: EndReason
    exit_feedback: str
    requested_at: datetime
    confirm_deadline: datetime | None  # mentee-initiated requests only (R-10)
    confirmed_at: datetime | None
    response_feedback: str | None
    status: EndRequestStatus
