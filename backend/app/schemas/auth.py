"""Request and response bodies for registration, login and passwords."""

from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, field_validator

from app.models.enums import AccountStatus
from app.schemas.common import Email, HttpUrl, Name, OtpCodeText, Password
from app.schemas.users import UserOut


class EmailIn(BaseModel):
    email: Email


class CodeSentOut(BaseModel):
    email: str
    status: AccountStatus
    code_expires_at: datetime
    resend_available_at: datetime


class VerifyCodeIn(BaseModel):
    email: Email
    code: OtpCodeText


class MentorRegistrationIn(BaseModel):
    email: Email
    full_name: Name
    # 1959 is the year IIT Madras was founded, so no alumnus graduated before it.
    graduation_year: int = Field(ge=1959, description="Four-digit year, no later than the current year.")
    password: Password | None = Field(
        default=None, description="At least 8 characters. If left out, a temporary password is emailed (D-02)."
    )
    current_role: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
    profile_url: HttpUrl
    domains: list[str] = Field(min_length=1, description="Mentoring domains, such as \"Tech / AI\"")
    years_experience: int = Field(ge=0, le=60)
    industry: str | None = Field(default=None, description="An industry label, such as \"Data Science\". Defaults to Other.")
    otp: OtpCodeText

    @field_validator("graduation_year")
    @classmethod
    def _not_in_the_future(cls, year: int) -> int:
        if year > date.today().year:
            raise ValueError("Graduation year can't be in the future.")
        return year


class LoginIn(BaseModel):
    email: Email
    password: Annotated[str, Field(min_length=1, max_length=128)]
    remember_me: bool = False


class TokenOut(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_at: datetime
    user: UserOut


class ChangePasswordIn(BaseModel):
    current_password: Annotated[str, Field(min_length=1, max_length=128)]
    new_password: Password
