"""Field types shared by the request schemas, and the error reply shape."""

import re
from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field, StringConstraints

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _normalise_email(value: str) -> str:
    value = value.strip().lower()
    if not _EMAIL.match(value):
        raise ValueError("Enter a valid email address.")
    return value


Email = Annotated[str, Field(max_length=254), AfterValidator(_normalise_email)]
Password = Annotated[str, Field(min_length=8, max_length=128)]
OtpCodeText = Annotated[str, Field(pattern=r"^\d{6}$", description="The 6-digit code from the email")]


def trimmed(max_length: int, min_length: int | None = 1):
    """A string with spaces trimmed from both ends and a length between `min_length` and `max_length`."""
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=min_length, max_length=max_length)]


Name = trimmed(120)
HttpUrl = Annotated[
    str,
    StringConstraints(strip_whitespace=True, max_length=500, pattern=r"^https?://\S+\.\S+"),
    Field(description="A full link starting with https://"),
]


class ErrorDetail(BaseModel):
    field: str = Field(description='Dotted field name, such as "profile.years_experience"')
    message: str


class ErrorBody(BaseModel):
    code: str = Field(description="Stable, machine-readable name, such as NOT_FOUND")
    message: str = Field(description="Safe to show to users")
    details: list[ErrorDetail] = Field(description="Field problems; empty for other errors")


class ErrorOut(BaseModel):
    """The shape of every error reply."""

    error: ErrorBody
