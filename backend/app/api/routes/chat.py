"""Chat (S2-9), by simple polling (D-07): the frontend asks for new messages every few seconds."""

import uuid
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Query, Request

from app.api.deps import Db, MenteeOrMentor
from app.api.openapi import errors
from app.core.rate_limit import limit
from app.schemas.mentorship import ConversationOut, MessageIn, MessageOut
from app.services import chat

router = APIRouter(prefix="/chats", tags=["Chat"])


@router.get("", response_model=list[ConversationOut], summary="My conversations")
def list_conversations(user: MenteeOrMentor, db: Db, request: Request) -> list[ConversationOut]:
    """Active mentorships first, then ended ones that have messages (read only). Each has its unread count and
    last message, for the chat list and the unread badges."""
    return chat.conversations(db, request, user)


@router.get("/{mentorship_id}/messages", response_model=list[MessageOut], summary="Messages in a conversation", openapi_extra=errors(NOT_FOUND=404))
def list_messages(
    mentorship_id: uuid.UUID,
    user: MenteeOrMentor,
    db: Db,
    after: Annotated[datetime | None, Query(description="Only messages after this time: the created_at of the newest message already shown")] = None,
) -> list[MessageOut]:
    """Oldest first. Without `after`, the latest 500."""
    return chat.messages(db, user, mentorship_id, after)


@router.post("/{mentorship_id}/messages", status_code=201, response_model=MessageOut, summary="Send a message", dependencies=[limit("chat-send", 60, 60)], openapi_extra=errors(NOT_FOUND=404, CHAT_CLOSED=409))
def send_message(mentorship_id: uuid.UUID, body: MessageIn, user: MenteeOrMentor, db: Db) -> MessageOut:
    """Only while the mentorship is active (R-12). At most 1000 characters."""
    return chat.send(db, user, mentorship_id, body.text)


@router.post("/{mentorship_id}/read", status_code=204, summary="Mark a conversation read", openapi_extra=errors(NOT_FOUND=404))
def mark_read(mentorship_id: uuid.UUID, user: MenteeOrMentor, db: Db) -> None:
    """Marks the other person's messages as read, when the conversation is opened."""
    chat.mark_read(db, user, mentorship_id)
