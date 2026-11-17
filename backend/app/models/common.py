"""Column helpers shared by the models, so ids, timestamps, foreign keys and enums are declared one way."""

import uuid
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import DateTime, Enum, ForeignKey, Uuid, func
from sqlalchemy.orm import MappedColumn, mapped_column


def utcnow() -> datetime:
    return datetime.now(UTC)


def uuid_pk() -> MappedColumn[Any]:
    """A uuid primary key, generated in Python so the id is known before the row is saved."""
    return mapped_column(Uuid, primary_key=True, default=uuid.uuid4)


def created_at() -> MappedColumn[Any]:
    """When the row was created. Set in Python, with the database clock as a fallback."""
    return mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now())


def updated_at() -> MappedColumn[Any]:
    return mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow, server_default=func.now()
    )


def required_timestamp() -> MappedColumn[Any]:
    return mapped_column(DateTime(timezone=True), nullable=False)


def optional_timestamp() -> MappedColumn[Any]:
    return mapped_column(DateTime(timezone=True), nullable=True)


def foreign_key(target: str, *, nullable: bool = False, ondelete: str = "RESTRICT", **kwargs: Any) -> MappedColumn[Any]:
    """A foreign key. Deletes are blocked by default, because records are never hard-deleted (R-13)."""
    return mapped_column(ForeignKey(target, ondelete=ondelete), nullable=nullable, **kwargs)


def enum_column(
    enum_class: type[StrEnum],
    type_name: str,
    *,
    nullable: bool = False,
    default: StrEnum | None = None,
) -> MappedColumn[Any]:
    """A column stored as a PostgreSQL enum type called `type_name`."""
    return mapped_column(
        Enum(enum_class, name=type_name, validate_strings=True),
        nullable=nullable,
        default=default,
        server_default=default.value if default is not None else None,
    )
