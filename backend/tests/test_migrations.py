"""The migrations produce the full schema, checked offline: Alembic writes the SQL without a database."""

import io

from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import Enum

import app.models  # noqa: F401
from app.db.base import Base
from app.reference import GUIDANCE_CATEGORIES, TAGS
from tests.conftest import alembic_config


def offline_sql(action: str, target: str) -> str:
    buffer = io.StringIO()
    config = alembic_config(output_buffer=buffer)
    getattr(command, action)(config, target, sql=True)
    return buffer.getvalue()


def enum_type_names() -> set[str]:
    return {
        column.type.name
        for table in Base.metadata.tables.values()
        for column in table.columns
        if isinstance(column.type, Enum)
    }


def test_there_is_a_single_migration_head():
    assert len(ScriptDirectory.from_config(alembic_config()).get_heads()) == 1


def test_upgrade_creates_every_table_index_and_enum_type():
    sql = offline_sql("upgrade", "head")

    for table in Base.metadata.tables.values():
        assert f"CREATE TABLE {table.name} (" in sql, table.name
        for index in table.indexes:
            assert f"INDEX {index.name} ON {table.name}" in sql, index.name
    for name in enum_type_names():
        assert f"CREATE TYPE {name} AS ENUM" in sql, name


def test_upgrade_keeps_the_business_rule_conditions():
    sql = offline_sql("upgrade", "head")

    assert "WHERE status = 'ACTIVE'" in sql
    assert "WHERE status = 'REQUESTED'" in sql
    assert "WHERE type = 'STALLED' AND status = 'OPEN'" in sql
    assert "WHERE is_primary" in sql


def test_upgrade_inserts_the_reference_rows():
    sql = offline_sql("upgrade", "head")

    assert sql.count("INSERT INTO guidance_categories") == len(GUIDANCE_CATEGORIES)
    assert sql.count("INSERT INTO tags") == sum(len(names) for names in TAGS.values())


def test_downgrade_removes_every_table_and_enum_type():
    sql = offline_sql("downgrade", "head:base")

    for table in Base.metadata.tables:
        assert f"DROP TABLE {table}" in sql, table
    for name in enum_type_names():
        assert f"DROP TYPE {name}" in sql, name
