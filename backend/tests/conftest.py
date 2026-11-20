"""Shared test fixtures.

Most tests need no database. Tests that need PostgreSQL use the `db_session` or `migrated_engine`
fixtures, which skip the test when TEST_DATABASE_URL isn't set or the database can't be reached.
"""

import os
import tempfile
from pathlib import Path

# Must be set before the app reads its settings.
os.environ.setdefault("ENVIRONMENT", "test")

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, make_url, text  # noqa: E402
from sqlalchemy.exc import OperationalError  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.main import create_app  # noqa: E402

BACKEND = Path(__file__).resolve().parent.parent
ALEMBIC_INI = BACKEND / "alembic.ini"


@pytest.fixture(autouse=True)
def fresh_rate_limits():
    """Every test starts with no recorded attempts, so tests can't throttle each other."""
    from app.core.rate_limit import limiter

    limiter.clear()
    yield
    limiter.clear()


@pytest.fixture
def app() -> FastAPI:
    return create_app()


@pytest.fixture
def client(app: FastAPI):
    with TestClient(app) as test_client:
        yield test_client


def alembic_config(database_url: str | None = None, **kwargs) -> Config:
    config = Config(str(ALEMBIC_INI), **kwargs)
    if database_url:
        config.attributes["database_url"] = database_url
    return config


_bundled_server = None  # kept referenced, so the bundled PostgreSQL runs until the test run ends


def _bundled_postgres_url() -> str | None:
    """Start the PostgreSQL bundled in the pgserver package (a dev dependency) and return a test database URL."""
    global _bundled_server
    try:
        import pgserver
        import psycopg
    except ImportError:
        return None
    # shortcut: pgserver breaks on paths with spaces, so its data lives in the temp folder; fine unless the
    # temp path itself has spaces, in which case set TEST_DATABASE_URL instead.
    _bundled_server = pgserver.get_server(Path(tempfile.gettempdir()) / "mentoring-test-postgres", cleanup_mode="stop")
    with psycopg.connect(_bundled_server.get_uri(), autocommit=True) as connection:
        if not connection.execute("SELECT 1 FROM pg_database WHERE datname = 'mentoring_test'").fetchone():
            connection.execute("CREATE DATABASE mentoring_test")
    return _bundled_server.get_uri("mentoring_test").replace("postgresql://", "postgresql+psycopg://", 1)


@pytest.fixture(scope="session")
def test_database_url() -> str:
    url = get_settings().test_database_url or _bundled_postgres_url()
    if not url:
        pytest.skip("No TEST_DATABASE_URL and no bundled PostgreSQL (pgserver), so this test is skipped.")
    database = make_url(url).database or ""
    if not database.endswith("_test"):
        pytest.exit(f"TEST_DATABASE_URL must name a database ending in _test, because the tests wipe it (got {database!r}).")
    engine = create_engine(url, connect_args={"connect_timeout": 3})
    try:
        with engine.connect():
            pass
    except OperationalError:
        pytest.skip("The test database can't be reached, so this test needs PostgreSQL and is skipped.")
    finally:
        engine.dispose()
    return url


@pytest.fixture(scope="session")
def migrated_engine(test_database_url: str):
    """The test database, wiped and migrated to the latest schema once per test run."""
    engine = create_engine(test_database_url)
    with engine.begin() as connection:
        connection.execute(text("DROP SCHEMA public CASCADE"))
        connection.execute(text("CREATE SCHEMA public"))
    command.upgrade(alembic_config(test_database_url), "head")
    yield engine
    engine.dispose()


@pytest.fixture
def db_session(migrated_engine):
    """A session whose changes are rolled back after each test, so tests never affect each other."""
    connection = migrated_engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    yield session
    session.close()
    transaction.rollback()
    connection.close()
