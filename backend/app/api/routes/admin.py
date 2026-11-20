"""The admin verification desk (S1-6)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Query, Request

from app.api.deps import AdminUser, Db
from app.api.openapi import errors
from app.models.enums import AcademicLevel, AccountStatus, UserRole
from app.schemas.admin import AdminUserDetail, AdminUserRow, AssignIn, DecisionIn, EscalationOut, OverviewOut
from app.services import admin_accounts, admin_pairing
from app.services.email import send_email

router = APIRouter(prefix="/admin", tags=["Admin: accounts"])


@router.get("/users", response_model=list[AdminUserRow], summary="List mentors or mentees", openapi_extra=errors(INVALID_ROLE=422, INVALID_INDUSTRY=422))
def list_users(
    admin: AdminUser,
    db: Db,
    request: Request,
    role: Annotated[UserRole, Query(description="MENTOR or MENTEE")],
    status: Annotated[
        list[AccountStatus] | None,
        Query(description="Repeat to combine. Default: every status except PENDING_OTP. The frontend's tabs use UNDER_REVIEW (new) and VERIFIED + RESTRICTED (active)."),
    ] = None,
    q: Annotated[str | None, Query(max_length=100, description="Search names, emails, roll numbers, roles and topics")] = None,
    industry: Annotated[str | None, Query(description='Mentors: an industry label, such as "Finance"')] = None,
    level: Annotated[AcademicLevel | None, Query(description="Mentees: an academic level")] = None,
) -> list[AdminUserRow]:
    """Newest first. Mentor rows include their active mentee count; mentee rows their mentor and completed sessions."""
    return admin_accounts.list_accounts(db, request, role, status, q, industry, level)


@router.get("/users/{user_id}", response_model=AdminUserDetail, summary="An account's full details", openapi_extra=errors(NOT_FOUND=404))
def user_detail(user_id: uuid.UUID, admin: AdminUser, db: Db, request: Request) -> AdminUserDetail:
    """Profile, uploaded documents (open them with GET /files/documents/{id}/link), mentorships and the decision history."""
    return admin_accounts.account_detail(db, request, admin_accounts.get_account(db, user_id))


@router.post("/users/{user_id}/approve", response_model=AdminUserDetail, summary="Approve a registration", openapi_extra=errors(CANNOT_CHANGE_ADMIN=400, NOT_FOUND=404, INVALID_STATUS=409))
def approve(user_id: uuid.UUID, admin: AdminUser, db: Db, request: Request, background: BackgroundTasks) -> AdminUserDetail:
    """UNDER_REVIEW to VERIFIED. Emails and notifies the person. A mentee whose need is "Other" goes to the
    manual-matching queue (R-06)."""
    user = admin_accounts.get_account(db, user_id)
    background.add_task(send_email, admin_accounts.approve(db, admin, user))
    return admin_accounts.account_detail(db, request, user)


@router.post("/users/{user_id}/reject", response_model=AdminUserDetail, summary="Reject a registration", openapi_extra=errors(CANNOT_CHANGE_ADMIN=400, NOT_FOUND=404, INVALID_STATUS=409, INVALID_REASON=422))
def reject(user_id: uuid.UUID, body: DecisionIn, admin: AdminUser, db: Db, request: Request, background: BackgroundTasks) -> AdminUserDetail:
    """UNDER_REVIEW to REJECTED, with a reason and feedback the person sees and is emailed. They can fix and resubmit."""
    user = admin_accounts.get_account(db, user_id)
    background.add_task(send_email, admin_accounts.reject(db, admin, user, body.reason, body.feedback))
    return admin_accounts.account_detail(db, request, user)


@router.post("/users/{user_id}/restrict", response_model=AdminUserDetail, summary="Restrict an account", openapi_extra=errors(CANNOT_CHANGE_ADMIN=400, NOT_FOUND=404, INVALID_STATUS=409, INVALID_REASON=422))
def restrict(user_id: uuid.UUID, body: DecisionIn, admin: AdminUser, db: Db, request: Request, background: BackgroundTasks) -> AdminUserDetail:
    """VERIFIED to RESTRICTED: the person can no longer log in, and sees the feedback when they try."""
    user = admin_accounts.get_account(db, user_id)
    background.add_task(send_email, admin_accounts.restrict(db, admin, user, body.reason, body.feedback))
    return admin_accounts.account_detail(db, request, user)


@router.post("/users/{user_id}/lift-restriction", response_model=AdminUserDetail, summary="Lift a restriction", openapi_extra=errors(CANNOT_CHANGE_ADMIN=400, NOT_FOUND=404, INVALID_STATUS=409))
def lift_restriction(user_id: uuid.UUID, admin: AdminUser, db: Db, request: Request) -> AdminUserDetail:
    """RESTRICTED back to VERIFIED, with a notification."""
    user = admin_accounts.get_account(db, user_id)
    admin_accounts.lift_restriction(db, admin, user)
    return admin_accounts.account_detail(db, request, user)


@router.get("/overview", response_model=OverviewOut, summary="Dashboard numbers", tags=["Admin: overview"])
def overview(admin: AdminUser, db: Db) -> OverviewOut:
    return admin_pairing.overview(db)


@router.get("/escalations", response_model=list[EscalationOut], summary="Open requests for the admin team", tags=["Admin: pairing"])
def list_escalations(admin: AdminUser, db: Db, request: Request) -> list[EscalationOut]:
    """Oldest first. In Sprint 1 these are STALLED mentees waiting for a manual pairing; CONFLICT ones come in Sprint 2."""
    return admin_pairing.open_escalations(db, request)


@router.post("/escalations/{escalation_id}/assign", response_model=EscalationOut, summary="Assign a mentor", tags=["Admin: pairing"], openapi_extra=errors(NOT_FOUND=404, ESCALATION_CLOSED=409, NOT_STALLED=409, MENTEE_ALREADY_MATCHED=409, MENTEE_UNAVAILABLE=409, MENTOR_AT_CAPACITY=409, MENTOR_UNAVAILABLE=409, TRY_AGAIN=409))
def assign_mentor(escalation_id: uuid.UUID, body: AssignIn, admin: AdminUser, db: Db, request: Request) -> EscalationOut:
    """Starts the mentorship with the same rules as a mentor accepting (R-04), and notifies both people."""
    return admin_pairing.escalation_out(db, request, admin_pairing.assign(db, admin, escalation_id, body.mentor_id))


@router.post("/escalations/{escalation_id}/reject", response_model=EscalationOut, summary="Reject a request", tags=["Admin: pairing"], openapi_extra=errors(NOT_FOUND=404, ESCALATION_CLOSED=409, INVALID_REASON=422))
def reject_escalation(escalation_id: uuid.UUID, body: DecisionIn, admin: AdminUser, db: Db, request: Request) -> EscalationOut:
    """The person who raised it is notified with the feedback."""
    return admin_pairing.escalation_out(db, request, admin_pairing.reject(db, admin, escalation_id, body.reason, body.feedback))
