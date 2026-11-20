"""Tests that need a real PostgreSQL database. They are skipped until TEST_DATABASE_URL points at one.

Note: these have not yet been run, because no database was available when they were written (P-35).
"""

import uuid

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from sqlalchemy import func, insert, inspect, select
from sqlalchemy.exc import IntegrityError

import app.models  # noqa: F401
from app.db.base import Base
from app.models import Escalation, GuidanceCategory, MenteeGuidanceNeed, MenteeProfile, MentorProfile, Mentorship, Tag, User
from app.models.enums import AcademicLevel, AccountStatus, EscalationType, MentorshipStatus, PrimaryCategory, UserRole
from app.reference import GUIDANCE_CATEGORIES, TAGS
from tests.conftest import alembic_config


def make_mentee(session, n: int) -> MenteeProfile:
    user = User(full_name=f"Mentee {n}", email=f"mentee{n}@ds.study.iitm.ac.in", role=UserRole.MENTEE, status=AccountStatus.VERIFIED)
    user.mentee_profile = MenteeProfile(roll_number=f"T{n}", academic_level=AcademicLevel.BS_DEGREE)
    session.add(user)
    session.flush()
    return user.mentee_profile


def make_mentor(session, n: int, capacity: int = 1) -> MentorProfile:
    user = User(full_name=f"Mentor {n}", email=f"mentor{n}@alumni.iitm.ac.in", role=UserRole.MENTOR, status=AccountStatus.VERIFIED)
    user.mentor_profile = MentorProfile(
        graduation_year=2022, current_position="Engineer", profile_url="https://example.com", years_experience=1, capacity=capacity
    )
    session.add(user)
    session.flush()
    return user.mentor_profile


def test_migrated_schema_matches_the_models(migrated_engine):
    with migrated_engine.connect() as connection:
        context = MigrationContext.configure(connection, opts={"compare_type": True})
        assert compare_metadata(context, Base.metadata) == []


def test_reference_rows_are_present(db_session):
    assert db_session.scalar(select(func.count()).select_from(GuidanceCategory)) == len(GUIDANCE_CATEGORIES)
    assert db_session.scalar(select(func.count()).select_from(Tag)) == sum(len(names) for names in TAGS.values())


def test_a_mentee_cannot_have_two_active_mentorships(db_session):
    mentee = make_mentee(db_session, 1)
    db_session.add_all([
        Mentorship(mentee=mentee, mentor=make_mentor(db_session, 1), status=MentorshipStatus.ACTIVE),
        Mentorship(mentee=mentee, mentor=make_mentor(db_session, 2), status=MentorshipStatus.ACTIVE),
    ])
    with pytest.raises(IntegrityError):
        db_session.flush()


def test_a_mentee_cannot_send_the_same_mentor_two_open_requests(db_session):
    mentee, mentor = make_mentee(db_session, 1), make_mentor(db_session, 1)
    db_session.add_all([Mentorship(mentee=mentee, mentor=mentor), Mentorship(mentee=mentee, mentor=mentor)])
    with pytest.raises(IntegrityError):
        db_session.flush()


def test_a_declined_request_can_be_sent_again(db_session):
    mentee, mentor = make_mentee(db_session, 1), make_mentor(db_session, 1)
    db_session.add_all([
        Mentorship(mentee=mentee, mentor=mentor, status=MentorshipStatus.DECLINED),
        Mentorship(mentee=mentee, mentor=mentor),
    ])
    db_session.flush()


def test_a_mentee_cannot_have_two_open_stalled_requests(db_session):
    mentee = make_mentee(db_session, 1)
    db_session.add_all([
        Escalation(type=EscalationType.STALLED, mentee=mentee, author=mentee.user),
        Escalation(type=EscalationType.STALLED, mentee=mentee, author=mentee.user),
    ])
    with pytest.raises(IntegrityError):
        db_session.flush()


def test_a_mentee_cannot_have_two_primary_needs(db_session):
    mentee = make_mentee(db_session, 1)
    first, second = db_session.scalars(select(GuidanceCategory).where(GuidanceCategory.primary_category == PrimaryCategory.JOB_CAREER).limit(2))
    mentee.needs = [MenteeGuidanceNeed(category=first, is_primary=True), MenteeGuidanceNeed(category=second, is_primary=True)]
    with pytest.raises(IntegrityError):
        db_session.flush()


def test_emails_must_be_lowercase(db_session):
    # Written straight to the table: the app lowercases emails itself (V-10), so this checks the database rule.
    row = {"id": uuid.uuid4(), "full_name": "Upper", "email": "Upper@ds.study.iitm.ac.in", "role": "MENTEE", "status": "VERIFIED"}
    with pytest.raises(IntegrityError):
        db_session.execute(insert(User.__table__).values(**row))


def test_mentor_capacity_must_be_at_least_one(db_session):
    with pytest.raises(IntegrityError):
        make_mentor(db_session, 1, capacity=0)


def test_migrations_can_be_undone_and_redone(test_database_url, migrated_engine):
    config = alembic_config(test_database_url)
    command.downgrade(config, "base")
    assert set(inspect(migrated_engine).get_table_names()) <= {"alembic_version"}
    command.upgrade(config, "head")
    assert set(Base.metadata.tables) <= set(inspect(migrated_engine).get_table_names())
