"""Celery worker and timetable for the scheduled jobs (S2-6). Needs Redis (REDIS_URL).

Run the worker and its timetable (beat) as two processes, from the backend folder:
    celery -A app.worker worker --pool=solo --loglevel=INFO
    celery -A app.worker beat --loglevel=INFO
(--pool=solo because Celery's default pool doesn't work on Windows, and Celery refuses `worker --beat` there.)
"""

from celery import Celery
from celery.schedules import crontab

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.services import end_requests, jobs
from app.services.storage import get_storage

celery_app = Celery("mentoring", broker=get_settings().redis_url)
celery_app.conf.update(
    timezone="Asia/Kolkata",
    beat_schedule={
        "escalate-expired-end-requests": {"task": "jobs.escalate_expired_end_requests", "schedule": crontab(minute=0)},
        "send-session-reminders": {"task": "jobs.send_session_reminders", "schedule": crontab(minute=0)},
        "delete-old-codes": {"task": "jobs.delete_old_codes", "schedule": crontab(hour=3, minute=0)},
        "monthly-compliance-report": {"task": "jobs.monthly_compliance_report", "schedule": crontab(day_of_month=1, hour=4, minute=0)},
    },
)


def _run(job) -> int:
    with SessionLocal() as session:
        return job(session)


@celery_app.task(name="jobs.escalate_expired_end_requests")
def escalate_expired_end_requests() -> int:
    return _run(end_requests.escalate_expired)


@celery_app.task(name="jobs.send_session_reminders")
def send_session_reminders() -> int:
    return _run(jobs.send_session_reminders)


@celery_app.task(name="jobs.delete_old_codes")
def delete_old_codes() -> int:
    return _run(jobs.delete_old_codes)


@celery_app.task(name="jobs.monthly_compliance_report")
def monthly_compliance_report() -> str:
    with SessionLocal() as session:
        return jobs.monthly_compliance_report(session, get_storage()).status.value
