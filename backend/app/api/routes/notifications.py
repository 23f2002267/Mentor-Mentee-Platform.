"""In-app notifications (S1-11)."""

from datetime import datetime
import uuid

from fastapi import APIRouter
from pydantic import BaseModel

from app.api.deps import CurrentUser, Db
from app.services import notifications

router = APIRouter(prefix="/notifications", tags=["Notifications"])


class NotificationOut(BaseModel):
    """Field names follow the frontend's dummy store: `text` and `read`."""

    id: uuid.UUID
    text: str
    link: str | None
    read: bool
    created_at: datetime


@router.get("", response_model=list[NotificationOut], summary="My notifications, newest first")
def list_notifications(user: CurrentUser, db: Db) -> list[NotificationOut]:
    """The newest 50."""
    return [
        NotificationOut(id=n.id, text=n.message, link=n.link, read=n.read_at is not None, created_at=n.created_at)
        for n in notifications.list_for(db, user.id)
    ]


@router.post("/read", status_code=204, summary="Mark all my notifications read")
def mark_read(user: CurrentUser, db: Db) -> None:
    notifications.mark_all_read(db, user.id)
