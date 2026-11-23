"""The mentor directory and match percentage (S1-7), the cards both sides see before a match, and the queue of
mentees waiting for an admin to pair them by hand (R-06)."""

import uuid
from collections.abc import Iterable

from fastapi import Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.errors import AppError
from app.models import Escalation, MenteeProfile, MentorProfile, Mentorship, User
from app.models.enums import AccountStatus, EscalationStatus, EscalationType, MentorshipStatus
from app.reference import INDUSTRY_LABELS, OTHER
from app.schemas.matching import MenteeCardOut, MenteeCardProfile, MentorCardOut, MentorCardProfile
from app.schemas.users import NeedOut
from app.services.users import photo_link


def match_percent(need_names: list[str], wanted_tags: list[str], mentor_domains: Iterable[str], mentor_tags: Iterable[str]) -> int:
    """The frontend's formula (matchPercent in the dummy store), moved to the server (P-09).

    A mentor domain matching one of the mentee's needs counts twice; a tag matching a wanted tag counts once.
    The share of points earned is scaled to 50-98%, so no mentor shows 0% or 100%.
    """
    total = len(need_names) * 2 + len(wanted_tags)
    if not total:
        return 50
    domains, tags = set(mentor_domains), set(mentor_tags)
    hits = sum(2 for name in need_names if name in domains) + sum(1 for tag in wanted_tags if tag in tags)
    return int(50 + 48 * hits / total + 0.5)  # rounds halves up, like JavaScript's Math.round


def active_counts(session: Session, mentor_ids: Iterable[uuid.UUID]) -> dict[uuid.UUID, int]:
    ids = list(mentor_ids)
    if not ids:
        return {}
    rows = session.execute(
        select(Mentorship.mentor_id, func.count())
        .where(Mentorship.mentor_id.in_(ids), Mentorship.status == MentorshipStatus.ACTIVE)
        .group_by(Mentorship.mentor_id)
    )
    return dict(rows.all())


def active_count(session: Session, mentor_id: uuid.UUID) -> int:
    return active_counts(session, [mentor_id]).get(mentor_id, 0)


def mentor_card(request: Request, mentor: MentorProfile, active: int, percent: int | None) -> MentorCardOut:
    return MentorCardOut(
        id=mentor.user_id,
        full_name=mentor.user.full_name,
        photo=photo_link(request, mentor.user),
        has_capacity=active < mentor.capacity,
        match_percent=percent,
        profile=MentorCardProfile(
            current_role=mentor.current_position,
            industry=INDUSTRY_LABELS[mentor.industry],
            graduation_year=mentor.graduation_year,
            years_experience=mentor.years_experience,
            domains=[c.name for c in mentor.domains],
            tags=[t.name for t in mentor.tags],
            about=mentor.about or "",
            availability=mentor.availability or "",
        ),
    )


def mentee_card(request: Request, mentee: MenteeProfile) -> MenteeCardOut:
    needs = sorted(mentee.needs, key=lambda need: not need.is_primary)
    return MenteeCardOut(
        id=mentee.user_id,
        full_name=mentee.user.full_name,
        photo=photo_link(request, mentee.user),
        profile=MenteeCardProfile(
            academic_level=mentee.academic_level,
            needs=[NeedOut(primary=n.category.primary_category, name=n.category.name, is_primary=n.is_primary) for n in needs],
            interests=[t.name for t in mentee.interests],
            about=mentee.about or "",
        ),
    )


def _verified_mentors(session: Session):
    return (
        select(MentorProfile)
        .join(MentorProfile.user)
        .where(User.status == AccountStatus.VERIFIED)
        .options(selectinload(MentorProfile.user), selectinload(MentorProfile.domains), selectinload(MentorProfile.tags))
    )


def _percent_for(viewer: User, mentor: MentorProfile, wanted: list[str] | None) -> int | None:
    mentee = viewer.mentee_profile
    if mentee is None:
        return None
    wanted_tags = wanted if wanted else [t.name for t in mentee.interests]
    return match_percent(
        [n.category.name for n in mentee.needs], wanted_tags, [c.name for c in mentor.domains], [t.name for t in mentor.tags]
    )


def directory(
    session: Session, request: Request, viewer: User, tags: list[str] | None = None, search: str | None = None
) -> list[MentorCardOut]:
    """Verified mentors with a free slot, best match first (the "Find a mentor" page and dashboard).

    `tags` keeps mentors with at least one of them, and also becomes the "wanted" topics for the match
    percentage, as the frontend's filter chips do. `search` looks in names, roles, tags and domains.
    """
    mentors = session.scalars(_verified_mentors(session)).all()
    counts = active_counts(session, [m.user_id for m in mentors])
    term = (search or "").strip().lower()
    cards = []
    for mentor in mentors:
        if counts.get(mentor.user_id, 0) >= mentor.capacity:
            continue
        tag_names = [t.name for t in mentor.tags]
        if tags and not set(tags) & set(tag_names):
            continue
        haystack = " ".join([mentor.user.full_name, mentor.current_position, *tag_names, *(c.name for c in mentor.domains)])
        if term and term not in haystack.lower():
            continue
        cards.append(mentor_card(request, mentor, counts.get(mentor.user_id, 0), _percent_for(viewer, mentor, tags)))
    cards.sort(key=lambda card: (-(card.match_percent or 0), card.full_name))
    return cards


def mentor_details(session: Session, request: Request, viewer: User, mentor_id: uuid.UUID) -> MentorCardOut:
    mentor = session.scalar(_verified_mentors(session).where(MentorProfile.user_id == mentor_id))
    if mentor is None:
        raise AppError(404, "NOT_FOUND", "Mentor not found.")
    return mentor_card(request, mentor, active_count(session, mentor_id), _percent_for(viewer, mentor, None))


def has_active_mentorship(session: Session, mentee_id: uuid.UUID) -> bool:
    return session.scalar(
        select(Mentorship.id).where(Mentorship.mentee_id == mentee_id, Mentorship.status == MentorshipStatus.ACTIVE)
    ) is not None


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
    if has_active_mentorship(session, mentee.user_id):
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
