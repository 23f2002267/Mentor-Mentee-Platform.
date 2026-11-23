"""Chat between a mentee and their mentor (S2-9), delivered by simple polling (D-07).

Open only while the mentorship is ACTIVE; after it ends, earlier messages stay readable but nothing new can be
sent (R-12). Conversations follow the frontend's conversationsFor: active ones, then ended ones with messages.
"""

import uuid
from datetime import datetime

from fastapi import Request
from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session, selectinload

from app.core.errors import AppError
from app.models import MenteeProfile, MentorProfile, Mentorship, Message, User
from app.models.common import utcnow
from app.models.enums import MentorshipStatus
from app.schemas.mentorship import ConversationOut, MessageOut
from app.services.users import photo_link

# shortcut: a thread returns at most this many messages per call, oldest first; add paging backwards if
# conversations ever grow past it.
MAX_MESSAGES = 500


def message_out(item: Message) -> MessageOut:
    return MessageOut(
        id=item.id,
        mentorship_id=item.mentorship_id,
        sender_id=item.sender_id,
        text=item.body,
        created_at=item.created_at,
        read=item.read_at is not None,
    )


def _mentorship(session: Session, user: User, mentorship_id: uuid.UUID) -> Mentorship:
    mentorship = session.get(Mentorship, mentorship_id)
    if mentorship is None or user.id not in (mentorship.mentee_id, mentorship.mentor_id):
        raise AppError(404, "NOT_FOUND", "Conversation not found.")
    if mentorship.status not in (MentorshipStatus.ACTIVE, MentorshipStatus.ENDED):
        raise AppError(404, "NOT_FOUND", "Conversation not found.")
    return mentorship


def conversations(session: Session, request: Request, user: User) -> list[ConversationOut]:
    mentorships = session.scalars(
        select(Mentorship)
        .where(
            or_(Mentorship.mentee_id == user.id, Mentorship.mentor_id == user.id),
            Mentorship.status.in_([MentorshipStatus.ACTIVE, MentorshipStatus.ENDED]),
        )
        .order_by(Mentorship.started_at)
        .options(
            selectinload(Mentorship.mentee).selectinload(MenteeProfile.user),
            selectinload(Mentorship.mentor).selectinload(MentorProfile.user),
        )
    ).all()
    ids = [m.id for m in mentorships]
    unread = dict(
        session.execute(
            select(Message.mentorship_id, func.count())
            .where(Message.mentorship_id.in_(ids), Message.sender_id != user.id, Message.read_at.is_(None))
            .group_by(Message.mentorship_id)
        ).all()
    )
    newest = (
        select(Message.mentorship_id, func.max(Message.created_at).label("at"))
        .where(Message.mentorship_id.in_(ids))
        .group_by(Message.mentorship_id)
        .subquery()
    )
    last = {
        item.mentorship_id: item
        for item in session.scalars(
            select(Message).join(newest, (Message.mentorship_id == newest.c.mentorship_id) & (Message.created_at == newest.c.at))
        )
    }
    result = []
    for m in mentorships:
        if m.status == MentorshipStatus.ENDED and m.id not in last:
            continue  # an ended mentorship with no messages has nothing to show
        partner = m.mentor.user if user.id == m.mentee_id else m.mentee.user
        result.append(ConversationOut(
            mentorship_id=m.id,
            status=m.status,
            partner_id=partner.id,
            partner_name=partner.full_name,
            partner_photo=photo_link(request, partner),
            unread=unread.get(m.id, 0),
            last_message=message_out(last[m.id]) if m.id in last else None,
        ))
    # Active conversations first, as on the frontend.
    return sorted(result, key=lambda c: c.status != MentorshipStatus.ACTIVE)


def messages(session: Session, user: User, mentorship_id: uuid.UUID, after: datetime | None) -> list[MessageOut]:
    """Oldest first. Polling passes the created_at of the newest message it has as `after`."""
    _mentorship(session, user, mentorship_id)
    query = select(Message).where(Message.mentorship_id == mentorship_id)
    if after is not None:
        query = query.where(Message.created_at > after)
        rows = session.scalars(query.order_by(Message.created_at, Message.id).limit(MAX_MESSAGES)).all()
    else:  # the latest ones
        rows = session.scalars(query.order_by(Message.created_at.desc(), Message.id.desc()).limit(MAX_MESSAGES)).all()[::-1]
    return [message_out(item) for item in rows]


def send(session: Session, user: User, mentorship_id: uuid.UUID, text: str) -> MessageOut:
    mentorship = _mentorship(session, user, mentorship_id)
    if mentorship.status != MentorshipStatus.ACTIVE:
        raise AppError(409, "CHAT_CLOSED", "This mentorship has ended, so no new messages can be sent.")
    item = Message(mentorship_id=mentorship_id, sender_id=user.id, body=text, created_at=utcnow())
    session.add(item)
    session.commit()
    return message_out(item)


def mark_read(session: Session, user: User, mentorship_id: uuid.UUID) -> None:
    """Marks the other person's messages in this conversation as read."""
    _mentorship(session, user, mentorship_id)
    session.execute(
        update(Message)
        .where(Message.mentorship_id == mentorship_id, Message.sender_id != user.id, Message.read_at.is_(None))
        .values(read_at=utcnow())
    )
    session.commit()
