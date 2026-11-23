"""The admin verification desk (S1-6)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Query, Request
from fastapi.responses import FileResponse

from app.api.deps import AdminUser, Db, Storage
from app.api.openapi import errors
from app.core.errors import AppError
from app.db.session import SessionLocal
from app.models import ComplianceReport
from app.models.enums import AcademicLevel, AccountStatus, ReportStatus, UserRole
from app.schemas.admin import (
    AdminUserDetail,
    AdminUserRow,
    AnalyticsOut,
    AssignIn,
    CapacityPromptIn,
    CapacityRequestOut,
    DecisionIn,
    EscalationOut,
    OverviewOut,
    ReportIn,
    ReportOut,
)
from app.services import admin_accounts, admin_pairing, analytics, capacity, reports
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
    """Oldest first. STALLED: a mentee waiting for a manual pairing. CONFLICT: a disputed or expired request to end
    a mentorship, with the mentor's name and what the person raising it wants."""
    return admin_pairing.open_escalations(db, request)


@router.post("/escalations/{escalation_id}/assign", response_model=EscalationOut, summary="Assign a mentor", tags=["Admin: pairing"], openapi_extra=errors(NOT_FOUND=404, ESCALATION_CLOSED=409, NOT_STALLED=409, MENTEE_ALREADY_MATCHED=409, MENTEE_UNAVAILABLE=409, MENTOR_AT_CAPACITY=409, MENTOR_UNAVAILABLE=409, TRY_AGAIN=409))
def assign_mentor(escalation_id: uuid.UUID, body: AssignIn, admin: AdminUser, db: Db, request: Request) -> EscalationOut:
    """Starts the mentorship with the same rules as a mentor accepting (R-04), and notifies both people."""
    return admin_pairing.escalation_out(db, request, admin_pairing.assign(db, admin, escalation_id, body.mentor_id))


@router.post("/escalations/{escalation_id}/resolve", response_model=EscalationOut, summary="Resolve a conflict", tags=["Admin: pairing"], openapi_extra=errors(NOT_FOUND=404, ESCALATION_CLOSED=409, NOT_CONFLICT=409, TRY_AGAIN=409))
def resolve_conflict(escalation_id: uuid.UUID, admin: AdminUser, db: Db, request: Request) -> EscalationOut:
    """CONFLICT only: ends the mentorship, closes its open end requests and notifies both people. A mentee whose
    need is "Other" goes back to the manual-matching queue; anyone else can look for a new mentor."""
    return admin_pairing.escalation_out(db, request, admin_pairing.resolve(db, admin, escalation_id))


@router.post("/escalations/{escalation_id}/reject", response_model=EscalationOut, summary="Reject a request", tags=["Admin: pairing"], openapi_extra=errors(NOT_FOUND=404, ESCALATION_CLOSED=409, INVALID_REASON=422, TRY_AGAIN=409))
def reject_escalation(escalation_id: uuid.UUID, body: DecisionIn, admin: AdminUser, db: Db, request: Request) -> EscalationOut:
    """The person who raised it is notified with the feedback. For a CONFLICT, the request to end the mentorship is
    withdrawn and the mentorship stays active."""
    return admin_pairing.escalation_out(db, request, admin_pairing.reject(db, admin, escalation_id, body.reason, body.feedback))


@router.post("/capacity-requests", status_code=201, response_model=CapacityRequestOut, summary="Ask a full mentor to take one more mentee", tags=["Admin: capacity"], openapi_extra=errors(NOT_FOUND=404, MENTOR_UNAVAILABLE=409, MENTOR_HAS_ROOM=409, MENTORS_AVAILABLE=409, CAPACITY_REQUEST_EXISTS=409, TRY_AGAIN=409))
def prompt_for_capacity(body: CapacityPromptIn, admin: AdminUser, db: Db) -> CapacityRequestOut:
    """Only when no verified mentor has a free slot, and only to a verified mentor who is full (US-09). The mentor
    sees the prompt on their dashboard and opts in or declines."""
    return CapacityRequestOut.model_validate(capacity.prompt(db, admin, body.mentor_id), from_attributes=True)


@router.get("/analytics", response_model=AnalyticsOut, summary="Weekly charts", tags=["Admin: overview"])
def analytics_charts(
    admin: AdminUser,
    db: Db,
    weeks: Annotated[int, Query(ge=1, le=52, description="How many weeks, ending with the current one")] = 8,
) -> AnalyticsOut:
    """Signups and sessions per week, and the mentee status pie chart, for the admin overview (S2-10)."""
    return analytics.analytics(db, weeks)


def report_out(report: ComplianceReport) -> ReportOut:
    return ReportOut(
        id=report.id,
        period_start=report.period_start,
        period_end=report.period_end,
        status=report.status,
        created_at=report.created_at,
        completed_at=report.completed_at,
        scheduled=report.requested_by is None,
    )


@router.post("/reports", status_code=202, response_model=ReportOut, summary="Ask for a compliance report", tags=["Admin: reports"], openapi_extra=errors(INVALID_PERIOD=422))
def request_report(body: ReportIn, admin: AdminUser, db: Db, storage: Storage, background: BackgroundTasks) -> ReportOut:
    """Builds a CSV of mentorship health, meeting frequency and qualitative progress for the period, after the
    response (S2-11). The admin is notified when it is ready; then download it from `/reports/{id}/file`."""
    report = reports.request_report(db, admin, body.period_start, body.period_end)
    background.add_task(reports.run_in_background, SessionLocal, storage, report.id)
    return report_out(report)


@router.get("/reports", response_model=list[ReportOut], summary="Compliance reports", tags=["Admin: reports"])
def list_reports(admin: AdminUser, db: Db) -> list[ReportOut]:
    """Newest first: the latest 50, including the monthly ones the scheduled job makes."""
    return [report_out(report) for report in reports.list_reports(db)]


@router.get("/reports/{report_id}/file", summary="Download a compliance report", tags=["Admin: reports"], response_class=FileResponse, openapi_extra=errors(NOT_FOUND=404, REPORT_NOT_READY=409))
def download_report(report_id: uuid.UUID, admin: AdminUser, db: Db, storage: Storage) -> FileResponse:
    """The CSV, once the report is DONE."""
    report = reports.get_report(db, report_id)
    if report.status != ReportStatus.DONE or not storage.exists(report.file_url):
        raise AppError(409, "REPORT_NOT_READY", "This report isn't ready yet, or it failed.")
    name = f"compliance-report-{report.period_start.isoformat()}-to-{report.period_end.isoformat()}.csv"
    return FileResponse(storage.path(report.file_url), media_type="text/csv", filename=name)
