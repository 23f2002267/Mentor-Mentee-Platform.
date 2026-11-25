"""Accounts and verification: users, email codes, uploaded documents, the admin audit trail and the
compliance reports admins ask for (S2-11, T-07)."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Index, String, Text, false, text
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from app.db.base import Base
from app.models.common import (
    created_at,
    enum_column,
    foreign_key,
    optional_timestamp,
    required_timestamp,
    updated_at,
    uuid_pk,
)
from app.models.enums import (
    AccountStatus,
    AdminActionType,
    DocumentType,
    OtpPurpose,
    RejectionReason,
    ReportStatus,
    UserRole,
)

if TYPE_CHECKING:
    from app.models.matching import Escalation
    from app.models.profiles import MenteeProfile, MentorProfile


class User(Base):
    """Every person who can log in: mentees, mentors and admins."""

    __tablename__ = "users"
    __table_args__ = (
        Index("ix_users_role_status", "role", "status"),
        CheckConstraint("email = lower(email)", name="email_lowercase"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    full_name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(254), unique=True)
    # Empty until a password is set, for example while an account is still PENDING_OTP (C-19).
    password_hash: Mapped[str | None] = mapped_column(String(255))
    # True after a temporary password is emailed (C-18).
    must_change_password: Mapped[bool] = mapped_column(default=False, server_default=false())
    role: Mapped[UserRole] = enum_column(UserRole, "user_role")
    status: Mapped[AccountStatus] = enum_column(AccountStatus, "account_status")
    photo_url: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = created_at()
    updated_at: Mapped[datetime] = updated_at()

    mentor_profile: Mapped[MentorProfile | None] = relationship(back_populates="user")
    mentee_profile: Mapped[MenteeProfile | None] = relationship(back_populates="user")
    documents: Mapped[list[VerificationDocument]] = relationship(back_populates="user")

    @validates("email")
    def _lowercase_email(self, key: str, value: str) -> str:
        return value.strip().lower() if value else value


class OtpCode(Base):
    """A hashed one-time email code. Deleted together with its user."""

    __tablename__ = "otp_codes"
    __table_args__ = (
        Index("ix_otp_codes_user_id_purpose", "user_id", "purpose"),
        Index("ix_otp_codes_expires_at", "expires_at"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = foreign_key("users.id", ondelete="CASCADE")
    code_hash: Mapped[str] = mapped_column(String(255))
    purpose: Mapped[OtpPurpose] = enum_column(OtpPurpose, "otp_purpose")
    attempts: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    created_at: Mapped[datetime] = created_at()
    expires_at: Mapped[datetime] = required_timestamp()
    used_at: Mapped[datetime | None] = optional_timestamp()

    user: Mapped[User] = relationship()


class RevokedToken(Base):
    """A login token that was logged out before it expired. A row can go once the token itself has expired."""

    __tablename__ = "revoked_tokens"
    __table_args__ = (Index("ix_revoked_tokens_expires_at", "expires_at"),)

    jti: Mapped[str] = mapped_column(String(32), primary_key=True)
    expires_at: Mapped[datetime] = required_timestamp()


class VerificationDocument(Base):
    """An uploaded proof: a student ID, degree certificate, alumni ID or offer letter."""

    __tablename__ = "verification_documents"
    __table_args__ = (Index("ix_verification_documents_user_id", "user_id"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = foreign_key("users.id")
    document_type: Mapped[DocumentType] = enum_column(DocumentType, "document_type")
    file_url: Mapped[str] = mapped_column(String(500))
    original_filename: Mapped[str] = mapped_column(String(255))
    file_type: Mapped[str] = mapped_column(String(100))
    size_bytes: Mapped[int]
    uploaded_at: Mapped[datetime] = created_at()

    user: Mapped[User] = relationship(back_populates="documents")


class AdminAction(Base):
    """The audit trail of admin decisions. A user's latest REJECT or RESTRICT holds the feedback they see."""

    __tablename__ = "admin_actions"
    __table_args__ = (Index("ix_admin_actions_target_user_id_created_at", "target_user_id", "created_at"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    admin_id: Mapped[uuid.UUID] = foreign_key("users.id")
    target_user_id: Mapped[uuid.UUID] = foreign_key("users.id")
    action: Mapped[AdminActionType] = enum_column(AdminActionType, "admin_action")
    reason: Mapped[RejectionReason | None] = enum_column(RejectionReason, "rejection_reason", nullable=True)
    feedback: Mapped[str | None] = mapped_column(Text)
    escalation_id: Mapped[uuid.UUID | None] = foreign_key("escalations.id", nullable=True)
    created_at: Mapped[datetime] = created_at()

    admin: Mapped[User] = relationship(foreign_keys=[admin_id])
    target_user: Mapped[User] = relationship(foreign_keys=[target_user_id])
    escalation: Mapped[Escalation | None] = relationship()


class ComplianceReport(Base):
    """A CSV summary of mentorship health for programme leadership. The file is built after the request."""

    __tablename__ = "compliance_reports"
    __table_args__ = (Index("ix_compliance_reports_created_at", "created_at"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    requested_by: Mapped[uuid.UUID | None] = foreign_key("users.id", nullable=True)  # empty for scheduled runs
    period_start: Mapped[date]
    period_end: Mapped[date]
    status: Mapped[ReportStatus] = enum_column(ReportStatus, "report_status", default=ReportStatus.QUEUED)
    file_url: Mapped[str | None] = mapped_column(String(500))  # storage key of the CSV, once DONE
    created_at: Mapped[datetime] = created_at()
    completed_at: Mapped[datetime | None] = optional_timestamp()
