"""Mentor and mentee profiles, guidance categories and the tag vocabulary."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Column, ForeignKey, Index, Integer, String, Table, Text, UniqueConstraint, Uuid, false, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.common import enum_column
from app.models.enums import AcademicLevel, Industry, PrimaryCategory, TagGroup

if TYPE_CHECKING:
    from app.models.accounts import User
    from app.models.matching import CapacityRequest, Escalation


class GuidanceCategory(Base):
    """Fixed list of guidance areas. The rows are inserted by the first migration."""

    __tablename__ = "guidance_categories"
    __table_args__ = (
        UniqueConstraint("primary_category", "name", name="uq_guidance_categories_primary_category_name"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    primary_category: Mapped[PrimaryCategory] = enum_column(PrimaryCategory, "primary_category")
    name: Mapped[str] = mapped_column(String(80))


class Tag(Base):
    """Fixed vocabulary for mentor tags and mentee interests (T-05). The rows are inserted by the first migration."""

    __tablename__ = "tags"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(40), unique=True)
    # Not called "group", which is reserved in PostgreSQL (C-24).
    tag_group: Mapped[TagGroup] = enum_column(TagGroup, "tag_group")


mentor_domains = Table(
    "mentor_domains",
    Base.metadata,
    Column("mentor_id", Uuid, ForeignKey("mentor_profiles.user_id", ondelete="RESTRICT"), primary_key=True),
    Column("category_id", Integer, ForeignKey("guidance_categories.id", ondelete="RESTRICT"), primary_key=True),
)

mentor_tags = Table(
    "mentor_tags",
    Base.metadata,
    Column("mentor_id", Uuid, ForeignKey("mentor_profiles.user_id", ondelete="RESTRICT"), primary_key=True),
    Column("tag_id", Integer, ForeignKey("tags.id", ondelete="RESTRICT"), primary_key=True),
)

mentee_interests = Table(
    "mentee_interests",
    Base.metadata,
    Column("mentee_id", Uuid, ForeignKey("mentee_profiles.user_id", ondelete="RESTRICT"), primary_key=True),
    Column("tag_id", Integer, ForeignKey("tags.id", ondelete="RESTRICT"), primary_key=True),
)


class MentorProfile(Base):
    __tablename__ = "mentor_profiles"
    __table_args__ = (
        CheckConstraint("years_experience >= 0", name="years_experience_not_negative"),
        CheckConstraint("capacity >= 1", name="capacity_at_least_one"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), primary_key=True)
    graduation_year: Mapped[int]
    # Called current_role in v1 and in the API. CURRENT_ROLE is reserved in PostgreSQL (C-15).
    current_position: Mapped[str] = mapped_column(String(150))
    industry: Mapped[Industry] = enum_column(Industry, "industry", default=Industry.OTHER)
    profile_url: Mapped[str] = mapped_column(String(500))
    years_experience: Mapped[int]
    capacity: Mapped[int] = mapped_column(default=1, server_default=text("1"))
    about: Mapped[str | None] = mapped_column(Text)
    availability: Mapped[str | None] = mapped_column(String(150))

    user: Mapped[User] = relationship(back_populates="mentor_profile")
    domains: Mapped[list[GuidanceCategory]] = relationship(secondary=mentor_domains)
    tags: Mapped[list[Tag]] = relationship(secondary=mentor_tags)
    # The extra-capacity prompt waiting for an answer, if any (S2-8). Loaded with the profile, so lists of
    # mentors cost one extra query, not one per mentor.
    pending_capacity_request: Mapped[CapacityRequest | None] = relationship(
        primaryjoin="and_(MentorProfile.user_id == foreign(CapacityRequest.mentor_id), CapacityRequest.status == 'PENDING')",
        viewonly=True,
        uselist=False,
        lazy="selectin",
    )


class MenteeProfile(Base):
    __tablename__ = "mentee_profiles"

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), primary_key=True)
    roll_number: Mapped[str] = mapped_column(String(20), unique=True)
    academic_level: Mapped[AcademicLevel] = enum_column(AcademicLevel, "academic_level")
    # Required when the guidance need is "Other".
    other_description: Mapped[str | None] = mapped_column(String(500))
    about: Mapped[str | None] = mapped_column(Text)

    user: Mapped[User] = relationship(back_populates="mentee_profile")
    needs: Mapped[list[MenteeGuidanceNeed]] = relationship(back_populates="mentee", cascade="all, delete-orphan")
    interests: Mapped[list[Tag]] = relationship(secondary=mentee_interests)
    # Loaded with the profile, so lists of mentees cost one extra query. Kept in step with Escalation.mentee in
    # memory, so a request that opens or closes one sees the change without reloading.
    escalations: Mapped[list[Escalation]] = relationship(back_populates="mentee", lazy="selectin")


class MenteeGuidanceNeed(Base):
    __tablename__ = "mentee_guidance_needs"
    __table_args__ = (
        # One primary need per mentee (R-17).
        Index("uq_mentee_guidance_needs_one_primary", "mentee_id", unique=True, postgresql_where=text("is_primary")),
    )

    mentee_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("mentee_profiles.user_id", ondelete="RESTRICT"), primary_key=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("guidance_categories.id", ondelete="RESTRICT"), primary_key=True)
    is_primary: Mapped[bool] = mapped_column(default=False, server_default=false())

    mentee: Mapped[MenteeProfile] = relationship(back_populates="needs")
    category: Mapped[GuidanceCategory] = relationship()
