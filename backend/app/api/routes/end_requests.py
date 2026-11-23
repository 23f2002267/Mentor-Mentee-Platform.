"""Ending a mentorship (S2-5)."""

import uuid

from fastapi import APIRouter

from app.api.deps import Db, MenteeOrMentor
from app.api.openapi import errors
from app.schemas.mentorship import EndRequestIn, EndRequestOut, EndResponseIn
from app.services import end_requests
from app.services.end_requests import end_request_out

router = APIRouter(prefix="/end-requests", tags=["Ending a mentorship"])


@router.get("", response_model=list[EndRequestOut], summary="My end requests")
def list_end_requests(user: MenteeOrMentor, db: Db) -> list[EndRequestOut]:
    """Every request to end one of the user's mentorships, from either side, newest first."""
    return [end_request_out(item) for item in end_requests.list_for(db, user)]


@router.get("/{request_id}", response_model=EndRequestOut, summary="One end request", openapi_extra=errors(NOT_FOUND=404))
def get_end_request(request_id: uuid.UUID, user: MenteeOrMentor, db: Db) -> EndRequestOut:
    return end_request_out(end_requests.get_for(db, user, request_id))


@router.post("", status_code=201, response_model=EndRequestOut, summary="Ask to end a mentorship", openapi_extra=errors(NOT_FOUND=404, MENTORSHIP_NOT_ACTIVE=409, END_REQUEST_EXISTS=409, CONFLICT_OPEN=409, TRY_AGAIN=409))
def create_end_request(body: EndRequestIn, user: MenteeOrMentor, db: Db) -> EndRequestOut:
    """Either side of an active mentorship, with a reason and exit feedback. The other side is notified. A mentee's
    request gives the mentor 5 days to answer, after which it goes to the admins; a mentor's has no deadline."""
    return end_request_out(end_requests.create(db, user, body.mentorship_id, body.reason, body.exit_feedback))


@router.post("/{request_id}/withdraw", response_model=EndRequestOut, summary="Withdraw my end request", openapi_extra=errors(NOT_ALLOWED=403, NOT_FOUND=404, END_REQUEST_CLOSED=409, TRY_AGAIN=409))
def withdraw_end_request(request_id: uuid.UUID, user: MenteeOrMentor, db: Db) -> EndRequestOut:
    """Only the person who asked, while it is PENDING. The mentorship stays active."""
    return end_request_out(end_requests.withdraw(db, user, request_id))


@router.post("/{request_id}/confirm", response_model=EndRequestOut, summary="Agree to end the mentorship", openapi_extra=errors(NOT_ALLOWED=403, NOT_FOUND=404, END_REQUEST_CLOSED=409, TRY_AGAIN=409))
def confirm_end_request(request_id: uuid.UUID, body: EndResponseIn, user: MenteeOrMentor, db: Db) -> EndRequestOut:
    """The other side, with their feedback. The mentorship ends and the person who asked is notified."""
    return end_request_out(end_requests.confirm(db, user, request_id, body.feedback))


@router.post("/{request_id}/dispute", response_model=EndRequestOut, summary="Dispute ending the mentorship", openapi_extra=errors(NOT_ALLOWED=403, NOT_FOUND=404, END_REQUEST_CLOSED=409, TRY_AGAIN=409))
def dispute_end_request(request_id: uuid.UUID, body: EndResponseIn, user: MenteeOrMentor, db: Db) -> EndRequestOut:
    """The other side, with their feedback. The case goes to the admins as a conflict; the mentorship stays active
    until an admin decides."""
    return end_request_out(end_requests.dispute(db, user, request_id, body.feedback))
