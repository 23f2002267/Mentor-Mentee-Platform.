"""Mentor cards, mentee cards and mentorship requests (S1-7, S1-8).

Cards hold what one person may see about another before they are matched. Contact details (email,
LinkedIn) are left out on purpose: they are revealed only for an ACTIVE match (US-04, S1-9).
"""

import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.models.enums import AcademicLevel, MentorshipStatus
from app.schemas.users import NeedOut


class MentorCardProfile(BaseModel):
    current_role: str
    industry: str
    graduation_year: int
    years_experience: int
    domains: list[str]
    tags: list[str]
    about: str
    availability: str


class MentorCardOut(BaseModel):
    id: uuid.UUID
    full_name: str
    photo: str | None
    has_capacity: bool
    match_percent: int | None = Field(description="How well the mentor fits the mentee's needs and interests, 50 to 98. Empty for admins.")
    profile: MentorCardProfile


class MenteeCardProfile(BaseModel):
    # No roll number: a student's email is their roll number plus @ds.study.iitm.ac.in, so showing it
    # would reveal their contact details before a match (V-12, US-04).
    academic_level: AcademicLevel
    needs: list[NeedOut]
    interests: list[str]
    about: str


class MenteeCardOut(BaseModel):
    id: uuid.UUID
    full_name: str
    photo: str | None
    profile: MenteeCardProfile


class RequestIn(BaseModel):
    mentor_id: uuid.UUID
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class RequestOut(BaseModel):
    id: uuid.UUID
    status: MentorshipStatus
    message: str
    requested_at: datetime
    responded_at: datetime | None
    mentee: MenteeCardOut
    mentor: MentorCardOut


class ContactOut(BaseModel):
    """The other person's contact details, shown only for an active match (US-04)."""

    email: str
    profile_url: str | None = Field(default=None, description="The mentor's LinkedIn or similar link")
    roll_number: str | None = Field(default=None, description="The mentee's roll number")


class MatchOut(BaseModel):
    id: uuid.UUID
    started_at: datetime | None
    assigned_by_admin: bool
    mentee: MenteeCardOut
    mentor: MentorCardOut
    contact: ContactOut


class AskAdminIn(BaseModel):
    topic: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
