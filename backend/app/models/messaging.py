"""Messages to people: in-app notifications (T-01) and chat between a mentee and their mentor (S2-9, delivered by
simple polling, D-07)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.common import created_at, foreign_key, optional_timestamp, uuid_pk

if TYPE_CHECKING:
    from app.models.accounts import User


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (Index("ix_notifications_user_id_created_at", "user_id", "created_at"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = foreign_key("users.id")
    message: Mapped[str] = mapped_column(String(300))
    # Frontend route to open, for example /mentor/dashboard.
    link: Mapped[str | None] = mapped_column(String(200))
    # Empty while unread.
    read_at: Mapped[datetime | None] = optional_timestamp()
    created_at: Mapped[datetime] = created_at()

    user: Mapped[User] = relationship()


class Message(Base):
    __tablename__ = "messages"
    __table_args__ = (Index("ix_messages_mentorship_id_created_at", "mentorship_id", "created_at"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    mentorship_id: Mapped[uuid.UUID] = foreign_key("mentorships.id")
    sender_id: Mapped[uuid.UUID] = foreign_key("users.id")
    body: Mapped[str] = mapped_column(String(1000))
    created_at: Mapped[datetime] = created_at()
    read_at: Mapped[datetime | None] = optional_timestamp()  # when the other person read it
