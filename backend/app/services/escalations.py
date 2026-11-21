"""Stalled requests: mentees waiting for an admin to pair them by hand."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Escalation, MenteeProfile, Mentorship
from app.models.enums import EscalationStatus, EscalationType, MentorshipStatus
from app.reference import OTHER


def open_stalled_request(session: Session, mentee_id: uuid.UUID) -> Escalation | None:
    return session.scalar(
        select(Escalation).where(
            Escalation.mentee_id == mentee_id,
            Escalation.type == EscalationType.STALLED,
            Escalation.status == EscalationStatus.OPEN,
        )
    )


def has_other_need(mentee: MenteeProfile) -> bool:
    return any(need.category.name == OTHER for need in mentee.needs)


def queue_for_manual_matching(session: Session, mentee: MenteeProfile) -> Escalation | None:
    """A mentee whose need is "Other" skips automatic matching and waits for an admin (R-06).

    Does nothing if the mentee has no "Other" need, already has a mentor, or is already waiting.
    """
    if not has_other_need(mentee) or open_stalled_request(session, mentee.user_id) is not None:
        return None
    has_mentor = session.scalar(
        select(Mentorship.id).where(Mentorship.mentee_id == mentee.user_id, Mentorship.status == MentorshipStatus.ACTIVE)
    )
    if has_mentor is not None:
        return None
    escalation = Escalation(
        type=EscalationType.STALLED,
        mentee=mentee,
        author=mentee.user,
        requested_topic=OTHER,
        reason="Needs manual matching",
        message=mentee.other_description,
    )
    session.add(escalation)
    return escalation
