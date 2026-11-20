"""Profile changes (S1-5). Matches what the frontend's profile pages send: {full_name, photo, profile: {...}}."""

from typing import Annotated, Any

from pydantic import BaseModel, Field, StringConstraints

from app.models.enums import AcademicLevel, DocumentType, PrimaryCategory
from app.schemas.common import HttpUrl, Name


class NeedIn(BaseModel):
    primary: PrimaryCategory
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    is_primary: bool = False


class MenteeProfileChanges(BaseModel):
    """Every field is optional. Only the fields sent are changed."""

    academic_level: AcademicLevel | None = None
    needs: list[NeedIn] | None = Field(default=None, min_length=1, max_length=5)
    interests: list[str] | None = None
    about: str | None = Field(default=None, max_length=2000)
    other_description: str | None = Field(default=None, max_length=500)


class MentorProfileChanges(BaseModel):
    """Every field is optional. Only the fields sent are changed."""

    current_role: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)] | None = None
    industry: str | None = Field(default=None, description='An industry label, such as "Data Science"')
    years_experience: int | None = Field(default=None, ge=0, le=60)
    tags: list[str] | None = None
    profile_url: HttpUrl | None = None
    availability: str | None = Field(default=None, max_length=150)
    about: str | None = Field(default=None, max_length=2000)
    domains: list[str] | None = Field(default=None, min_length=1)


class ProfileUpdateIn(BaseModel):
    full_name: Name | None = None
    photo: str | None = Field(
        default=None,
        max_length=1_500_000,  # a 1 MB image as a data URL, with room to spare
        description="A new photo as an image data URL (at most 1 MB), null to remove it, or the current photo "
        "link to keep it. Leave it out to keep the photo.",
    )
    profile: dict[str, Any] | None = Field(
        default=None,
        description="For a mentee, the fields of MenteeProfileChanges. For a mentor, the fields of MentorProfileChanges.",
    )


class DocumentUploadMeta(BaseModel):
    document_type: DocumentType | None = None
