"""How a user is returned by the API.

Field names and values follow what the frontend's screens read (frontend/src/stores/platform.js), so the frontend can
swap its dummy data for these responses with as little change as possible. In particular, mentor
`current_role`, `industry` labels and review-feedback `reason` labels are what the frontend already uses.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel

from app.models.enums import AcademicLevel, AccountStatus, DocumentType, PrimaryCategory, UserRole


class NeedOut(BaseModel):
    primary: PrimaryCategory
    name: str
    is_primary: bool


class ReviewFeedbackOut(BaseModel):
    reason: str
    feedback: str


class MenteeProfileOut(BaseModel):
    roll_number: str
    academic_level: AcademicLevel
    other_description: str
    needs: list[NeedOut]
    interests: list[str]
    about: str
    document: str | None  # file name of the latest student ID upload
    waiting_for_admin: bool = False  # an "Ask Admin" or manual-matching request is open (R-09)


class MentorProfileOut(BaseModel):
    graduation_year: int
    current_role: str
    industry: str
    profile_url: str
    years_experience: int
    capacity: int
    domains: list[str]
    tags: list[str]
    about: str
    availability: str
    proofs: list[str]  # the profile link, then the uploaded file names
    capacity_prompt: bool = False  # an admin asked this mentor to take one more mentee (S2-8)


class UserOut(BaseModel):
    id: uuid.UUID
    full_name: str
    email: str
    role: UserRole
    status: AccountStatus
    created_at: datetime
    photo: str | None  # full link to the photo, usable directly in an <img> tag
    must_change_password: bool
    review_feedback: ReviewFeedbackOut | None  # set for REJECTED and RESTRICTED accounts
    profile: MenteeProfileOut | MentorProfileOut | None  # None for admins


class DocumentOut(BaseModel):
    id: uuid.UUID
    document_type: DocumentType
    original_filename: str
    file_type: str
    size_bytes: int
    uploaded_at: datetime
