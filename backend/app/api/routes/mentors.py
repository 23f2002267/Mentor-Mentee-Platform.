"""The mentor directory (S1-7)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import Db, require_verified_role
from app.api.openapi import errors
from app.models import User
from app.models.enums import UserRole
from app.schemas.matching import MentorCardOut
from app.services import matching

router = APIRouter(prefix="/mentors", tags=["Matching"])

MenteeOrAdmin = Annotated[User, Depends(require_verified_role(UserRole.MENTEE, UserRole.ADMIN))]


@router.get("", response_model=list[MentorCardOut], summary="Available mentors, best match first")
def list_mentors(
    user: MenteeOrAdmin,
    db: Db,
    request: Request,
    tags: Annotated[list[str] | None, Query(description="Keep mentors with at least one of these topics. Repeat to add more.")] = None,
    q: Annotated[str | None, Query(max_length=100, description="Search names, roles, topics and domains")] = None,
) -> list[MentorCardOut]:
    """Verified mentors with a free slot. For a mentee, each card has a match percentage based on their needs and
    interests, or on `tags` when given (as the "Find a mentor" filters work). Contact details aren't included."""
    return matching.directory(db, request, user, tags, q)


@router.get("/{mentor_id}", response_model=MentorCardOut, summary="One mentor's card", openapi_extra=errors(NOT_FOUND=404))
def mentor_details(mentor_id: uuid.UUID, user: MenteeOrAdmin, db: Db, request: Request) -> MentorCardOut:
    return matching.mentor_details(db, request, user, mentor_id)
