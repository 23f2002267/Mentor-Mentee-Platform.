"""In-app notifications. The messages and links match the ones the frontend's dummy store creates."""

import uuid

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import Notification, User
from app.models.common import utcnow
from app.models.enums import AccountStatus, UserRole


def notify(session: Session, user_id: uuid.UUID, message: str, link: str | None = None) -> None:
    session.add(Notification(user_id=user_id, message=message[:300], link=link))


def notify_admins(session: Session, message: str, link: str | None = None) -> None:
    admin_ids = session.scalars(
        select(User.id).where(User.role == UserRole.ADMIN, User.status == AccountStatus.VERIFIED)
    )
    for admin_id in admin_ids:
        notify(session, admin_id, message, link)


def admin_review_link(user: User) -> str:
    """Where an admin reviews this person's account."""
    return "/admin/mentors?tab=new" if user.role == UserRole.MENTOR else "/admin/mentees?tab=new"


# shortcut: only the newest 50 are returned, with no paging; add paging if people keep more than that.
LIST_LIMIT = 50


def list_for(session: Session, user_id: uuid.UUID) -> list[Notification]:
    return list(
        session.scalars(
            select(Notification).where(Notification.user_id == user_id).order_by(Notification.created_at.desc()).limit(LIST_LIMIT)
        )
    )


def mark_all_read(session: Session, user_id: uuid.UUID) -> None:
    session.execute(
        update(Notification)
        .where(Notification.user_id == user_id, Notification.read_at.is_(None))
        .values(read_at=utcnow())
    )
    session.commit()
