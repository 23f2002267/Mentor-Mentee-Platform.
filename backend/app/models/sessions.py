"""Mentoring sessions, the mentee's feedback and the mentor's meeting log.

Built in Sprint 1, ahead of the official plan (P-14, P-16).
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Index, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.common import created_at, enum_column, foreign_key, required_timestamp, uuid_pk
from app.models.enums import MentorLogCategory, Sentiment, SessionStatus

if TYPE_CHECKING:
    from app.models.matching import Mentorship


class MentorshipSession(Base):
    """A scheduled meeting. Named MentorshipSession so it isn't confused with a database session."""

    __tablename__ = "sessions"
    __table_args__ = (
        Index("ix_sessions_mentorship_id_scheduled_at", "mentorship_id", "scheduled_at"),
        CheckConstraint("duration_mins > 0", name="duration_positive"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    mentorship_id: Mapped[uuid.UUID] = foreign_key("mentorships.id")
    topic: Mapped[str] = mapped_column(String(150))
    scheduled_at: Mapped[datetime] = required_timestamp()
    duration_mins: Mapped[int] = mapped_column(default=60, server_default=text("60"))
    meeting_link: Mapped[str] = mapped_column(String(500))
    agenda: Mapped[str | None] = mapped_column(Text)
    status: Mapped[SessionStatus] = enum_column(SessionStatus, "session_status", default=SessionStatus.SCHEDULED)
    created_at: Mapped[datetime] = created_at()

    mentorship: Mapped[Mentorship] = relationship(back_populates="sessions")
    feedback: Mapped[SessionFeedback | None] = relationship(back_populates="session")
    log: Mapped[SessionLog | None] = relationship(back_populates="session")


class SessionFeedback(Base):
    """The mentee's view of a session: a sentiment and a comment, never a numeric rating."""

    __tablename__ = "session_feedback"

    id: Mapped[uuid.UUID] = uuid_pk()
    session_id: Mapped[uuid.UUID] = foreign_key("sessions.id", unique=True)
    sentiment: Mapped[Sentiment] = enum_column(Sentiment, "sentiment")
    comment: Mapped[str] = mapped_column(Text)
    submitted_at: Mapped[datetime] = created_at()

    session: Mapped[MentorshipSession] = relationship(back_populates="feedback")


class SessionLog(Base):
    """The mentor's meeting log (T-04). Submitting it marks the session COMPLETED."""

    __tablename__ = "session_logs"
    __table_args__ = (CheckConstraint("meeting_number >= 1", name="meeting_number_positive"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    session_id: Mapped[uuid.UUID] = foreign_key("sessions.id", unique=True)
    meeting_number: Mapped[int]
    category: Mapped[MentorLogCategory] = enum_column(MentorLogCategory, "mentor_log_category")
    notes: Mapped[str] = mapped_column(Text)
    submitted_at: Mapped[datetime] = created_at()

    session: Mapped[MentorshipSession] = relationship(back_populates="log")
