"""Matching: mentor requests and active mentorships, and escalations to the admin team."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Index, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.common import created_at, enum_column, foreign_key, optional_timestamp, uuid_pk
from app.models.enums import (
    CapacityRequestStatus,
    EndReason,
    EndRequestStatus,
    EscalationStatus,
    EscalationType,
    EscalationWants,
    MentorshipStatus,
)

if TYPE_CHECKING:
    from app.models.accounts import User
    from app.models.profiles import MenteeProfile, MentorProfile
    from app.models.sessions import MentorshipSession


class Mentorship(Base):
    """A mentee-mentor pair, from the mentee's request (REQUESTED) to the end of the mentorship (ENDED)."""

    __tablename__ = "mentorships"
    __table_args__ = (
        Index("ix_mentorships_mentee_id_status", "mentee_id", "status"),
        Index("ix_mentorships_mentor_id_status", "mentor_id", "status"),
        # One ACTIVE mentorship per mentee (R-01).
        Index(
            "uq_mentorships_one_active_per_mentee",
            "mentee_id",
            unique=True,
            postgresql_where=text("status = 'ACTIVE'"),
        ),
        # No second open request to the same mentor (R-02).
        Index(
            "uq_mentorships_one_open_request_per_pair",
            "mentee_id",
            "mentor_id",
            unique=True,
            postgresql_where=text("status = 'REQUESTED'"),
        ),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    mentee_id: Mapped[uuid.UUID] = foreign_key("mentee_profiles.user_id")
    mentor_id: Mapped[uuid.UUID] = foreign_key("mentor_profiles.user_id")
    # The admin who paired them manually. Empty when the mentor accepted a request.
    assigned_by: Mapped[uuid.UUID | None] = foreign_key("users.id", nullable=True)
    status: Mapped[MentorshipStatus] = enum_column(
        MentorshipStatus, "mentorship_status", default=MentorshipStatus.REQUESTED
    )
    message: Mapped[str | None] = mapped_column(String(200))
    requested_at: Mapped[datetime] = created_at()
    responded_at: Mapped[datetime | None] = optional_timestamp()
    started_at: Mapped[datetime | None] = optional_timestamp()
    ended_at: Mapped[datetime | None] = optional_timestamp()

    mentee: Mapped[MenteeProfile] = relationship()
    mentor: Mapped[MentorProfile] = relationship()
    assigner: Mapped[User | None] = relationship()
    sessions: Mapped[list[MentorshipSession]] = relationship(back_populates="mentorship")


class Escalation(Base):
    """A case for the admin team: a STALLED mentee who needs a mentor, or a CONFLICT about ending a mentorship.

    A CONFLICT links to the end request behind it (C-12), added by migration 0002.
    """

    __tablename__ = "escalations"
    __table_args__ = (
        Index("ix_escalations_type_status_created_at", "type", "status", "created_at"),
        # One OPEN stalled request per mentee (R-16).
        Index(
            "uq_escalations_one_open_stalled_per_mentee",
            "mentee_id",
            unique=True,
            postgresql_where=text("type = 'STALLED' AND status = 'OPEN'"),
        ),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    type: Mapped[EscalationType] = enum_column(EscalationType, "escalation_type")
    mentee_id: Mapped[uuid.UUID] = foreign_key("mentee_profiles.user_id")
    mentorship_id: Mapped[uuid.UUID | None] = foreign_key("mentorships.id", nullable=True)
    end_request_id: Mapped[uuid.UUID | None] = foreign_key("end_requests.id", nullable=True)
    author_id: Mapped[uuid.UUID] = foreign_key("users.id")
    requested_topic: Mapped[str | None] = mapped_column(String(150))
    reason: Mapped[str | None] = mapped_column(String(150))
    wants: Mapped[EscalationWants | None] = enum_column(EscalationWants, "escalation_wants", nullable=True)
    message: Mapped[str | None] = mapped_column(Text)
    status: Mapped[EscalationStatus] = enum_column(EscalationStatus, "escalation_status", default=EscalationStatus.OPEN)
    resolved_by: Mapped[uuid.UUID | None] = foreign_key("users.id", nullable=True)
    created_at: Mapped[datetime] = created_at()
    resolved_at: Mapped[datetime | None] = optional_timestamp()

    mentee: Mapped[MenteeProfile] = relationship(back_populates="escalations")
    mentorship: Mapped[Mentorship | None] = relationship()
    end_request: Mapped[EndRequest | None] = relationship()
    author: Mapped[User] = relationship(foreign_keys=[author_id])
    resolver: Mapped[User | None] = relationship(foreign_keys=[resolved_by])


class EndRequest(Base):
    """A request to end an ACTIVE mentorship (S2-5). The other side confirms or disputes it; the person who
    asked can withdraw it. Only a mentee's request has a deadline (R-10)."""

    __tablename__ = "end_requests"
    __table_args__ = (
        Index("ix_end_requests_mentorship_id_status", "mentorship_id", "status"),
        Index("ix_end_requests_status_confirm_deadline", "status", "confirm_deadline"),
        # One PENDING end request per mentorship (R-15).
        Index(
            "uq_end_requests_one_pending_per_mentorship",
            "mentorship_id",
            unique=True,
            postgresql_where=text("status = 'PENDING'"),
        ),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    mentorship_id: Mapped[uuid.UUID] = foreign_key("mentorships.id")
    initiated_by: Mapped[uuid.UUID] = foreign_key("users.id")
    reason: Mapped[EndReason] = enum_column(EndReason, "end_reason")
    exit_feedback: Mapped[str] = mapped_column(Text)
    requested_at: Mapped[datetime] = created_at()
    confirm_deadline: Mapped[datetime | None] = optional_timestamp()
    confirmed_at: Mapped[datetime | None] = optional_timestamp()
    response_feedback: Mapped[str | None] = mapped_column(Text)
    status: Mapped[EndRequestStatus] = enum_column(EndRequestStatus, "end_request_status", default=EndRequestStatus.PENDING)

    mentorship: Mapped[Mentorship] = relationship()
    initiator: Mapped[User] = relationship()


class CapacityRequest(Base):
    """An admin's prompt asking a full mentor to take one more mentee (S2-8). Accepting adds 1 to the capacity."""

    __tablename__ = "capacity_requests"
    __table_args__ = (
        Index("ix_capacity_requests_mentor_id_status", "mentor_id", "status"),
        # One open prompt per mentor.
        Index(
            "uq_capacity_requests_one_pending_per_mentor",
            "mentor_id",
            unique=True,
            postgresql_where=text("status = 'PENDING'"),
        ),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    mentor_id: Mapped[uuid.UUID] = foreign_key("mentor_profiles.user_id")
    requested_by: Mapped[uuid.UUID | None] = foreign_key("users.id", nullable=True)
    status: Mapped[CapacityRequestStatus] = enum_column(
        CapacityRequestStatus, "capacity_request_status", default=CapacityRequestStatus.PENDING
    )
    created_at: Mapped[datetime] = created_at()
    responded_at: Mapped[datetime | None] = optional_timestamp()

    mentor: Mapped[MentorProfile] = relationship()
