"""Compliance reports (S2-11, Module G): a CSV of mentorship health, meeting frequency and qualitative progress.

An admin asks for one; it is built after the response (a FastAPI background task, so it needs no Redis), and the
Celery worker builds one for the previous month on the 1st. One row per mentorship that was active at some point
in the period. Dates are India dates; the period includes both ends.
"""

import csv
import io
import logging
import uuid
from collections import Counter
from contextlib import AbstractContextManager
from datetime import date, datetime, time, timedelta
from typing import Callable

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.errors import AppError
from app.models import ComplianceReport, Escalation, MenteeProfile, MentorProfile, Mentorship, MentorshipSession, User
from app.models.common import utcnow
from app.models.enums import (
    EscalationStatus,
    EscalationType,
    MentorLogCategory,
    MentorshipStatus,
    ReportStatus,
    Sentiment,
    SessionStatus,
)
from app.services.analytics import INDIA
from app.services.notifications import notify
from app.services.storage import LocalStorage

logger = logging.getLogger(__name__)

MAX_PERIOD_DAYS = 366

COLUMNS = [
    "Mentee", "Mentee email", "Mentor", "Mentor email", "Status", "Started", "Ended",
    "Sessions scheduled", "Sessions completed", "Last meeting",
    "Mentee feedback: positive", "Mentee feedback: neutral", "Mentee feedback: negative",
    "Mentor logs: positive", "Mentor logs: needs attention", "Mentor logs: progress",
    "Latest mentor note", "Open conflict", "Health",
]


def _start_of(day: date) -> datetime:
    return datetime.combine(day, time(), INDIA)


def _india_date(moment: datetime | None) -> str:
    return moment.astimezone(INDIA).date().isoformat() if moment else ""


def _safe(text: str) -> str:
    """Text people typed, made inert for spreadsheets: a cell starting with = + - @ would run as a formula."""
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


def request_report(session: Session, admin: User | None, period_start: date, period_end: date) -> ComplianceReport:
    if period_end < period_start:
        raise AppError(422, "INVALID_PERIOD", "The period must end on or after its start.")
    if (period_end - period_start).days >= MAX_PERIOD_DAYS:
        raise AppError(422, "INVALID_PERIOD", "Choose a period of at most a year.")
    report = ComplianceReport(requested_by=admin.id if admin else None, period_start=period_start, period_end=period_end)
    session.add(report)
    session.commit()
    return report


def list_reports(session: Session) -> list[ComplianceReport]:
    # shortcut: the newest 50 only; add paging if programme leadership keeps more history than that.
    return list(session.scalars(select(ComplianceReport).order_by(ComplianceReport.created_at.desc()).limit(50)))


def get_report(session: Session, report_id: uuid.UUID) -> ComplianceReport:
    report = session.get(ComplianceReport, report_id)
    if report is None:
        raise AppError(404, "NOT_FOUND", "Report not found.")
    return report


def build_csv(session: Session, period_start: date, period_end: date) -> str:
    start, end = _start_of(period_start), _start_of(period_end + timedelta(days=1))
    mentorships = session.scalars(
        select(Mentorship)
        .where(
            Mentorship.status.in_([MentorshipStatus.ACTIVE, MentorshipStatus.ENDED]),
            Mentorship.started_at < end,
            or_(Mentorship.ended_at.is_(None), Mentorship.ended_at >= start),
        )
        .order_by(Mentorship.started_at)
        .options(
            selectinload(Mentorship.mentee).selectinload(MenteeProfile.user),
            selectinload(Mentorship.mentor).selectinload(MentorProfile.user),
            selectinload(Mentorship.sessions).selectinload(MentorshipSession.feedback),
            selectinload(Mentorship.sessions).selectinload(MentorshipSession.log),
        )
    ).all()
    in_conflict = set(
        session.scalars(
            select(Escalation.mentorship_id).where(
                Escalation.type == EscalationType.CONFLICT,
                Escalation.status == EscalationStatus.OPEN,
                Escalation.mentorship_id.in_([m.id for m in mentorships]),
            )
        )
    )

    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow([f"Compliance report, {period_start.isoformat()} to {period_end.isoformat()} (India time)"])
    writer.writerow(COLUMNS)
    if not mentorships:
        writer.writerow(["No mentorships were active or ended during this period."])
    for m in mentorships:
        held = [s for s in m.sessions if start <= s.scheduled_at < end and s.status != SessionStatus.CANCELLED]
        completed = [s for s in held if s.status == SessionStatus.COMPLETED]
        feedback = Counter(s.feedback.sentiment for s in held if s.feedback)
        logs = [s.log for s in held if s.log]
        categories = Counter(log.category for log in logs)
        latest = max(logs, key=lambda log: log.submitted_at, default=None)
        worrying = (
            feedback[Sentiment.NEGATIVE] > 0
            or categories[MentorLogCategory.NEEDS_ATTENTION] > 0
            or m.id in in_conflict
            or (m.status == MentorshipStatus.ACTIVE and not completed)
        )
        health = "Ended" if m.status == MentorshipStatus.ENDED else "Needs attention" if worrying else "On track"
        writer.writerow([
            _safe(m.mentee.user.full_name), m.mentee.user.email, _safe(m.mentor.user.full_name), m.mentor.user.email,
            m.status.value, _india_date(m.started_at), _india_date(m.ended_at),
            len(held), len(completed), _india_date(max((s.scheduled_at for s in completed), default=None)),
            feedback[Sentiment.POSITIVE], feedback[Sentiment.NEUTRAL], feedback[Sentiment.NEGATIVE],
            categories[MentorLogCategory.POSITIVE], categories[MentorLogCategory.NEEDS_ATTENTION],
            categories[MentorLogCategory.PROGRESS],
            _safe(latest.notes) if latest else "", "Yes" if m.id in in_conflict else "No", health,
        ])
    return out.getvalue()


def run_report(session: Session, storage: LocalStorage, report_id: uuid.UUID) -> ComplianceReport:
    """Builds a QUEUED report and saves the CSV. A failure marks it FAILED and is logged, never raised."""
    report = session.get(ComplianceReport, report_id, with_for_update=True)
    if report is None or report.status != ReportStatus.QUEUED:
        return report  # already taken by another run
    report.status = ReportStatus.RUNNING
    session.commit()
    try:
        key = f"reports/{report.id}.csv"
        # utf-8-sig, so Excel shows names with accents correctly.
        storage.save(key, build_csv(session, report.period_start, report.period_end).encode("utf-8-sig"))
        report.file_url = key
        report.status = ReportStatus.DONE
    except Exception:
        session.rollback()
        logger.exception("Compliance report %s failed", report_id)
        report = session.get(ComplianceReport, report_id)
        report.status = ReportStatus.FAILED
    report.completed_at = utcnow()
    if report.requested_by is not None:
        period = f"{report.period_start.isoformat()} to {report.period_end.isoformat()}"
        text = f"Your compliance report for {period} is ready." if report.status == ReportStatus.DONE else f"Your compliance report for {period} failed. Please try again."
        notify(session, report.requested_by, text, "/admin/dashboard")
    session.commit()
    return report


def run_in_background(open_session: Callable[[], AbstractContextManager[Session]], storage: LocalStorage, report_id: uuid.UUID) -> None:
    """For a background task: the request's own database session is closed by the time this runs."""
    with open_session() as session:
        run_report(session, storage, report_id)


def previous_month(today: date) -> tuple[date, date]:
    end = today.replace(day=1) - timedelta(days=1)
    return end.replace(day=1), end
