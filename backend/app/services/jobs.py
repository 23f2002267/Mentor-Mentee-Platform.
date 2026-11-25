"""Scheduled jobs (S2-6). Plain functions, so they can be tested and run without Celery; app/worker.py runs
them on a timetable.

Emails are still sent straight after each request (FastAPI background tasks), not through Celery, so the API
keeps working without Redis.
"""

from datetime import datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, selectinload

from app.models import MenteeProfile, MentorProfile, Mentorship, MentorshipSession, OtpCode, RevokedToken
from app.models.common import utcnow
from app.models.enums import MentorshipStatus, SessionStatus
from app.services import reports
from app.services.analytics import INDIA
from app.services.notifications import notify
from app.services.storage import LocalStorage

OTP_KEEP = timedelta(days=1)  # expired codes are kept a day, in case a support question comes up
REMINDER_AHEAD = timedelta(hours=24)


def delete_old_codes(session: Session, now: datetime | None = None) -> int:
    """Daily: removes email codes that expired more than a day ago, and logged-out tokens that have expired anyway.
    Returns the number of codes removed."""
    now = now or utcnow()
    result = session.execute(delete(OtpCode).where(OtpCode.expires_at < now - OTP_KEEP))
    session.execute(delete(RevokedToken).where(RevokedToken.expires_at < now))
    session.commit()
    return result.rowcount


def send_session_reminders(session: Session, now: datetime | None = None) -> int:
    """Hourly: reminds both people of each session starting 23 to 24 hours from now.

    Each hourly run covers the next one-hour slice, so every session is reminded once.
    shortcut: a run the worker misses (it was down) skips that hour's reminders; record a reminded_at column
    if that ever matters.
    """
    now = now or utcnow()
    upcoming = session.scalars(
        select(MentorshipSession)
        .join(Mentorship)
        .where(
            MentorshipSession.status == SessionStatus.SCHEDULED,
            Mentorship.status == MentorshipStatus.ACTIVE,
            MentorshipSession.scheduled_at > now + REMINDER_AHEAD - timedelta(hours=1),
            MentorshipSession.scheduled_at <= now + REMINDER_AHEAD,
        )
        .options(
            selectinload(MentorshipSession.mentorship).selectinload(Mentorship.mentee).selectinload(MenteeProfile.user),
            selectinload(MentorshipSession.mentorship).selectinload(Mentorship.mentor).selectinload(MentorProfile.user),
        )
    ).all()
    for item in upcoming:
        mentee, mentor = item.mentorship.mentee.user, item.mentorship.mentor.user
        notify(session, mentee.id, f'Reminder: "{item.topic}" with {mentor.full_name} is tomorrow.', "/mentee/sessions")
        notify(session, mentor.id, f'Reminder: "{item.topic}" with {mentee.full_name} is tomorrow.', "/mentor/sessions")
    session.commit()
    return len(upcoming)


def monthly_compliance_report(session: Session, storage: LocalStorage, now: datetime | None = None):
    """On the 1st of each month: a compliance report for the previous month (S2-11)."""
    start, end = reports.previous_month((now or utcnow()).astimezone(INDIA).date())
    report = reports.request_report(session, None, start, end)
    return reports.run_report(session, storage, report.id)
