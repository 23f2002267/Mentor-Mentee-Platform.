"""Admin analytics (S2-10): the overview's weekly signups and sessions chart and the mentee status pie chart.

Weeks start on Monday, as in the frontend's weeklyCounts, in India time: the users are IIT Madras students and
alumni. The mentor's own sessions-per-week chart is drawn by the frontend from GET /sessions.
"""

from datetime import datetime, time, timedelta, timezone

from sqlalchemy import exists, func, literal_column, select
from sqlalchemy.orm import Session

from app.models import Mentorship, MentorshipSession, User
from app.models.common import utcnow
from app.models.enums import AccountStatus, MentorshipStatus, SessionStatus, UserRole
from app.schemas.admin import AnalyticsOut, MenteeStatusCounts

INDIA = timezone(timedelta(hours=5, minutes=30))  # India has no daylight saving time


def _week_of(column):
    # Literals, not bound parameters, so GROUP BY repeats exactly the same expression as SELECT.
    return func.date_trunc(literal_column("'week'"), func.timezone(literal_column("INTERVAL '5:30'"), column))  # a fixed offset, so no time-zone database is needed


def _weekly(session: Session, column, first_week, weeks: int, *conditions) -> list[int]:
    start = datetime.combine(first_week, time(), INDIA)
    week = _week_of(column)
    rows = session.execute(
        select(week, func.count())
        .where(column >= start, column < start + timedelta(weeks=weeks), *conditions)
        .group_by(week)
    ).all()
    by_week = {starts.date(): count for starts, count in rows}
    return [by_week.get(first_week + timedelta(weeks=i), 0) for i in range(weeks)]


def analytics(session: Session, weeks: int, now: datetime | None = None) -> AnalyticsOut:
    today = (now or utcnow()).astimezone(INDIA).date()
    first_week = today - timedelta(days=today.weekday(), weeks=weeks - 1)

    by_status = dict(
        session.execute(select(User.status, func.count()).where(User.role == UserRole.MENTEE).group_by(User.status)).all()
    )
    has_mentor = exists().where(Mentorship.mentee_id == User.id, Mentorship.status == MentorshipStatus.ACTIVE)
    matched = session.scalar(
        select(func.count()).select_from(User).where(User.role == UserRole.MENTEE, User.status == AccountStatus.VERIFIED, has_mentor)
    )
    return AnalyticsOut(
        week_starts=[first_week + timedelta(weeks=i) for i in range(weeks)],
        signups=_weekly(
            session, User.created_at, first_week, weeks,
            User.role != UserRole.ADMIN, User.status != AccountStatus.PENDING_OTP,
        ),
        sessions=_weekly(
            session, MentorshipSession.scheduled_at, first_week, weeks, MentorshipSession.status != SessionStatus.CANCELLED
        ),
        mentee_status=MenteeStatusCounts(
            matched=matched,
            looking_for_mentor=by_status.get(AccountStatus.VERIFIED, 0) - matched,
            under_review=by_status.get(AccountStatus.UNDER_REVIEW, 0),
            rejected_or_restricted=by_status.get(AccountStatus.REJECTED, 0) + by_status.get(AccountStatus.RESTRICTED, 0),
        ),
    )
