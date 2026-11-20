"""The admin verification desk (S1-6)."""

import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.models.enums import AdminActionType, EscalationStatus, EscalationType, MentorshipStatus
from app.schemas.sessions import FeedbackEntryOut
from app.schemas.users import DocumentOut, UserOut


class AdminUserRow(UserOut):
    """A row in the admin's mentor or mentee table."""

    active_mentees: int | None = Field(default=None, description="Mentors only")
    mentor_name: str | None = Field(default=None, description="Mentees only: their active mentor, if any")
    completed_sessions: int | None = Field(default=None, description="Mentees only")


class MentorshipSummary(BaseModel):
    id: uuid.UUID
    status: MentorshipStatus
    counterpart_id: uuid.UUID
    counterpart_name: str
    started_at: datetime | None
    ended_at: datetime | None
    meeting_count: int


class ActionOut(BaseModel):
    action: AdminActionType
    reason: str | None
    feedback: str | None
    admin_name: str
    created_at: datetime


class AdminUserDetail(AdminUserRow):
    documents: list[DocumentOut]
    mentorships: list[MentorshipSummary]
    actions: list[ActionOut]
    feedback: list[FeedbackEntryOut]  # written feedback from both sides, newest first (US-13)


class DecisionIn(BaseModel):
    """Same fields as the frontend's reject and restrict forms."""

    reason: str = Field(description='"Invalid proof", "Incomplete details" or "Other"')
    feedback: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]


class EscalationOut(BaseModel):
    id: uuid.UUID
    type: EscalationType
    status: EscalationStatus
    requested_topic: str | None
    reason: str | None
    message: str | None
    created_at: datetime
    author_name: str
    mentee: UserOut


class AssignIn(BaseModel):
    mentor_id: uuid.UUID


class OverviewOut(BaseModel):
    """The numbers on the admin dashboard. Accounts still waiting for their email code aren't counted."""

    mentors: int
    mentees: int
    verified_users: int
    under_review: int
    open_stalled: int
    open_conflicts: int
    active_mentorships: int
    mentees_without_mentor: int
