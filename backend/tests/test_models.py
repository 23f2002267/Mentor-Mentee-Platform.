"""The models match ER v2 and compile to valid PostgreSQL, checked without a database."""

import importlib.util

from sqlalchemy import DateTime, Enum
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import configure_mappers
from sqlalchemy.schema import CreateIndex, CreateTable

import app.models  # noqa: F401
from app.db.base import Base
from app.reference import GUIDANCE_CATEGORIES, TAGS
from tests.conftest import BACKEND

SPRINT_1_TABLES = {
    "users", "otp_codes", "verification_documents", "admin_actions",
    "mentor_profiles", "mentee_profiles", "guidance_categories", "mentor_domains", "mentee_guidance_needs",
    "tags", "mentor_tags", "mentee_interests", "mentorships", "escalations", "notifications",
    "sessions", "session_feedback", "session_logs",
}
SPRINT_2_TABLES = {"end_requests", "messages", "capacity_requests", "compliance_reports", "revoked_tokens"}

SPRINT_1_ENUM_TYPES = {
    "primary_category", "tag_group", "user_role", "account_status", "academic_level", "industry", "otp_purpose",
    "document_type", "mentorship_status", "escalation_type", "escalation_wants", "escalation_status",
    "session_status", "admin_action", "rejection_reason", "sentiment", "mentor_log_category",
}
SPRINT_2_ENUM_TYPES = {"end_reason", "end_request_status", "capacity_request_status", "report_status"}

# Names PostgreSQL reserves, which would need quoting everywhere if used as column names (C-15, C-24).
RESERVED_WORDS = {"current_role", "current_user", "group", "order", "user", "table", "select", "session_user"}

# Business rules the database enforces with partial unique indexes: name -> (table, columns, condition).
RULE_INDEXES = {
    "uq_mentorships_one_active_per_mentee": ("mentorships", ["mentee_id"], "status = 'ACTIVE'"),
    "uq_mentorships_one_open_request_per_pair": ("mentorships", ["mentee_id", "mentor_id"], "status = 'REQUESTED'"),
    "uq_escalations_one_open_stalled_per_mentee": ("escalations", ["mentee_id"], "type = 'STALLED' AND status = 'OPEN'"),
    "uq_mentee_guidance_needs_one_primary": ("mentee_guidance_needs", ["mentee_id"], "is_primary"),
    "uq_end_requests_one_pending_per_mentorship": ("end_requests", ["mentorship_id"], "status = 'PENDING'"),
    "uq_capacity_requests_one_pending_per_mentor": ("capacity_requests", ["mentor_id"], "status = 'PENDING'"),
}


def all_columns():
    return [column for table in Base.metadata.tables.values() for column in table.columns]


def test_relationships_are_valid():
    configure_mappers()


def test_exactly_the_sprint_1_and_2_tables_exist():
    assert set(Base.metadata.tables) == SPRINT_1_TABLES | SPRINT_2_TABLES


def test_every_table_and_index_compiles_for_postgresql():
    dialect = postgresql.dialect()
    for table in Base.metadata.sorted_tables:
        CreateTable(table).compile(dialect=dialect)
        for index in table.indexes:
            CreateIndex(index).compile(dialect=dialect)


def test_enum_types_match_er_v2():
    names = {column.type.name for column in all_columns() if isinstance(column.type, Enum)}
    assert names == SPRINT_1_ENUM_TYPES | SPRINT_2_ENUM_TYPES


def test_every_timestamp_stores_its_time_zone():
    for column in all_columns():
        if isinstance(column.type, DateTime):
            assert column.type.timezone, f"{column.table.name}.{column.name} has no time zone"


def test_no_column_uses_a_reserved_word():
    used = {column.name for column in all_columns()} & RESERVED_WORDS
    assert not used
    assert "current_position" in Base.metadata.tables["mentor_profiles"].columns
    assert "tag_group" in Base.metadata.tables["tags"].columns


def test_business_rules_have_partial_unique_indexes():
    for name, (table_name, columns, condition) in RULE_INDEXES.items():
        index = next(i for i in Base.metadata.tables[table_name].indexes if i.name == name)
        assert index.unique
        assert [column.name for column in index.columns] == columns
        assert str(index.dialect_options["postgresql"]["where"]) == condition


def test_only_otp_codes_are_deleted_with_their_user():
    for table in Base.metadata.tables.values():
        for key in table.foreign_keys:
            expected = "CASCADE" if table.name == "otp_codes" else "RESTRICT"
            assert key.ondelete == expected, f"{table.name}.{key.parent.name}"


def test_migration_reference_rows_match_app_reference():
    path = next((BACKEND / "alembic" / "versions").glob("*0001_sprint_1_schema.py"))
    spec = importlib.util.spec_from_file_location("migration_0001", path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)

    assert migration.GUIDANCE_CATEGORIES == [(primary.value, name) for primary, name in GUIDANCE_CATEGORIES]
    assert migration.TAGS == [(group.value, name) for group, names in TAGS.items() for name in names]
    assert set(migration.ENUM_TYPES) == SPRINT_1_ENUM_TYPES
