"""The logged-in user's own profile and documents (S1-5)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, File, Form, Request, UploadFile

from app.api.deps import CurrentUser, Db, MenteeOrMentor, Storage, VerifiedMentor
from app.api.openapi import errors
from app.models.enums import DocumentType
from app.schemas.matching import MatchOut
from app.schemas.profiles import ProfileUpdateIn
from app.schemas.users import DocumentOut, UserOut
from app.services import capacity, mentorship_requests, profiles
from app.services.storage import MAX_DOCUMENT_BYTES
from app.services.users import build_user_out, sorted_documents

router = APIRouter(prefix="/me", tags=["Profile"])


@router.patch("/profile", response_model=UserOut, summary="Edit my profile", openapi_extra=errors(NO_PROFILE=400, DUPLICATE_NEED=422, ONE_PRIMARY_NEED=422, INVALID_CATEGORY=422, INVALID_DOMAIN=422, INVALID_INDUSTRY=422, INVALID_TAG=422, INVALID_PHOTO=422, PHOTO_TOO_LARGE=422))
def update_profile(body: ProfileUpdateIn, user: CurrentUser, db: Db, storage: Storage, request: Request) -> UserOut:
    """Allowed while the account is under review or rejected too. Email, roll number and graduation year can't change."""
    profiles.update_profile(db, storage, user, body)
    return build_user_out(db, user, request)


@router.post("/capacity-request/accept", response_model=UserOut, summary="Take one more mentee (mentors)", tags=["Extra capacity"], openapi_extra=errors(NO_CAPACITY_REQUEST=404))
def accept_capacity_request(mentor: VerifiedMentor, db: Db, request: Request) -> UserOut:
    """Answers an admin's prompt (US-09): the mentor's capacity goes up by 1 at once and the admins are told."""
    capacity.answer(db, mentor, accept=True)
    return build_user_out(db, mentor, request)


@router.post("/capacity-request/decline", response_model=UserOut, summary="Decline taking one more mentee (mentors)", tags=["Extra capacity"], openapi_extra=errors(NO_CAPACITY_REQUEST=404))
def decline_capacity_request(mentor: VerifiedMentor, db: Db, request: Request) -> UserOut:
    """Answers an admin's prompt: the capacity stays as it is and the admins are told."""
    capacity.answer(db, mentor, accept=False)
    return build_user_out(db, mentor, request)


@router.post("/resubmit", response_model=UserOut, summary="Send a rejected registration for review again", openapi_extra=errors(NOT_REJECTED=409))
def resubmit(user: CurrentUser, db: Db, request: Request) -> UserOut:
    profiles.resubmit(db, user)
    return build_user_out(db, user, request)


@router.get("/documents", response_model=list[DocumentOut], summary="My uploaded documents")
def list_documents(user: CurrentUser) -> list[DocumentOut]:
    return [DocumentOut.model_validate(d, from_attributes=True) for d in sorted_documents(user)]


@router.post("/documents", status_code=201, response_model=DocumentOut, summary="Upload a verification document", openapi_extra=errors(NO_PROFILE=400, NOT_REJECTED=409, TOO_MANY_DOCUMENTS=409, INVALID_DOCUMENT_TYPE=422, INVALID_FILE=422, INVALID_FILE_TYPE=422, FILE_TOO_LARGE=422))
def upload_document(
    user: CurrentUser,
    db: Db,
    storage: Storage,
    file: Annotated[UploadFile, File(description="PDF, JPG or PNG, at most 5 MB")],
    document_type: Annotated[
        DocumentType | None,
        Form(description="Mentees: STUDENT_ID (default) or ADMISSION_LETTER. Mentors: DEGREE_CERTIFICATE, ALUMNI_ID, OFFER_LETTER or OTHER (default)."),
    ] = None,
) -> DocumentOut:
    """Only while the registration is rejected, for example a clearer student ID (F-22, issue #11). Then call
    `POST /me/resubmit` to send the account back for review."""
    document = profiles.add_document(db, storage, user, file.file.read(MAX_DOCUMENT_BYTES + 1), file.filename, document_type)
    return DocumentOut.model_validate(document, from_attributes=True)


@router.delete("/documents/{document_id}", status_code=204, summary="Delete one of my documents", openapi_extra=errors(NOT_FOUND=404, NOT_REJECTED=409, LAST_DOCUMENT=409))
def delete_document(document_id: uuid.UUID, user: CurrentUser, db: Db, storage: Storage) -> None:
    """Only while the registration is rejected. To replace a document, upload the new one, then delete the old
    one: a mentee must keep at least one (issue #11)."""
    profiles.delete_document(db, storage, user, document_id)


@router.get("/mentorships", response_model=list[MatchOut], summary="My active mentorships, with contact details")
def my_mentorships(user: MenteeOrMentor, db: Db, request: Request) -> list[MatchOut]:
    """A mentee gets their mentor (at most one); a mentor gets their mentees. Each includes the other person's
    email, and the mentor's link or the mentee's roll number. Only active matches are returned (US-04)."""
    return [mentorship_requests.match_out(db, request, m, user) for m in mentorship_requests.active_matches(db, user)]
