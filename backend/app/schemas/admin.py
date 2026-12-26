"""The admin verification desk (S1-6)."""

import uuid
from datetime import date, datetime
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.models.enums import AdminActionType, CapacityRequestStatus, EscalationStatus, EscalationType, MentorshipStatus, ReportStatus
from app.schemas.mentorship import FeedbackEntryOut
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
    # CONFLICT only: the mentorship being ended, and what the person raising it wants.
    mentorship_id: uuid.UUID | None = None
    mentor_name: str | None = None
    wants: str | None = Field(default=None, description='"Completion", "Cancellation" or "Change Mentor"')
    end_request_id: uuid.UUID | None = None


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
    mentorships_failed: int
    mentorships_completed: int


class CapacityPromptIn(BaseModel):
    mentor_id: uuid.UUID


class CapacityRequestOut(BaseModel):
    id: uuid.UUID
    mentor_id: uuid.UUID
    status: CapacityRequestStatus
    created_at: datetime
    responded_at: datetime | None


class MenteeStatusCounts(BaseModel):
    matched: int
    looking_for_mentor: int
    under_review: int
    rejected_or_restricted: int


class AnalyticsOut(BaseModel):
    """Weekly counts for the admin charts, on Monday-based weeks in India time, oldest week first (S2-10)."""

    week_starts: list[date]
    signups: list[int] = Field(description="New mentor and mentee accounts per week, not counting unfinished sign-ups")
    sessions: list[int] = Field(description="Sessions scheduled to take place in each week, not counting cancelled ones")
    mentee_status: MenteeStatusCounts


class ReportIn(BaseModel):
    period_start: date = Field(description="First day of the period (India date)")
    period_end: date = Field(description="Last day of the period, included. At most a year after the start.")


class ReportOut(BaseModel):
    id: uuid.UUID
    period_start: date
    period_end: date
    status: ReportStatus
    created_at: datetime
    completed_at: datetime | None
    scheduled: bool = Field(description="True when the monthly job made it, rather than an admin")
