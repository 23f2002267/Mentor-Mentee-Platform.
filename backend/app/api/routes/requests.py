"""Mentor requests (S1-8)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request

from app.api.deps import Db, VerifiedMentee, VerifiedMentor, require_verified_role
from app.api.openapi import errors
from app.models import User
from app.models.enums import UserRole
from app.schemas.matching import AskAdminIn, RequestIn, RequestOut
from app.services import mentorship_requests as requests

router = APIRouter(prefix="/mentorship-requests", tags=["Matching"])

MenteeOrMentor = Annotated[User, Depends(require_verified_role(UserRole.MENTEE, UserRole.MENTOR))]


@router.post("", status_code=201, response_model=RequestOut, summary="Ask a mentor to mentor me", openapi_extra=errors(NOT_FOUND=404, ALREADY_MATCHED=409, ALREADY_REQUESTED=409, TOO_MANY_REQUESTS=409, MENTOR_AT_CAPACITY=409))
def send_request(body: RequestIn, mentee: VerifiedMentee, db: Db, request: Request) -> RequestOut:
    """Refused if the mentee already has a mentor, has 3 open requests, already asked this mentor, or the mentor is full."""
    return requests.request_out(db, request, requests.send(db, mentee, body.mentor_id, body.message))


@router.get("", response_model=list[RequestOut], summary="Open requests")
def list_requests(user: MenteeOrMentor, db: Db, request: Request) -> list[RequestOut]:
    """For a mentee, the requests they've sent. For a mentor, the ones they've received. Oldest first."""
    return [requests.request_out(db, request, item) for item in requests.list_requests(db, user)]


@router.post("/{request_id}/withdraw", response_model=RequestOut, summary="Withdraw my request", openapi_extra=errors(NOT_FOUND=404, REQUEST_CLOSED=409))
def withdraw(request_id: uuid.UUID, mentee: VerifiedMentee, db: Db, request: Request) -> RequestOut:
    return requests.request_out(db, request, requests.withdraw(db, mentee, request_id))


@router.post("/{request_id}/accept", response_model=RequestOut, summary="Accept a request", openapi_extra=errors(NOT_FOUND=404, REQUEST_CLOSED=409, MENTEE_ALREADY_MATCHED=409, MENTEE_UNAVAILABLE=409, MENTOR_AT_CAPACITY=409, MENTOR_UNAVAILABLE=409, TRY_AGAIN=409))
def accept(request_id: uuid.UUID, mentor: VerifiedMentor, db: Db, request: Request) -> RequestOut:
    """Starts the mentorship. The mentee's other requests lapse, and if the mentor is now full, their other
    requests are declined (R-04)."""
    return requests.request_out(db, request, requests.accept(db, mentor, request_id))


@router.post("/{request_id}/decline", response_model=RequestOut, summary="Decline a request", openapi_extra=errors(NOT_FOUND=404, REQUEST_CLOSED=409))
def decline(request_id: uuid.UUID, mentor: VerifiedMentor, db: Db, request: Request) -> RequestOut:
    """The mentee and the admins are notified."""
    return requests.request_out(db, request, requests.decline(db, mentor, request_id))


@router.post("/ask-admin", status_code=204, summary="Ask an admin to find me a mentor", openapi_extra=errors(ALREADY_MATCHED=409, OPEN_REQUESTS_EXIST=409, ALREADY_WAITING=409))
def ask_admin(body: AskAdminIn, mentee: VerifiedMentee, db: Db) -> None:
    """Only with no mentor, no open requests and no earlier request still waiting (R-09). Admins are notified."""
    requests.ask_admin(db, mentee, body.topic, body.message)
