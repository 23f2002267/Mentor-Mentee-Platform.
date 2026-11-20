"""The health endpoint answers whether or not the database is reachable."""

from sqlalchemy.exc import OperationalError

from app.db.session import get_db


class FakeSession:
    """Stands in for a database session, so these tests don't need PostgreSQL."""

    def __init__(self, reachable: bool) -> None:
        self.reachable = reachable

    def execute(self, statement):
        if not self.reachable:
            raise OperationalError("SELECT 1", {}, Exception("connection refused"))


def test_health_when_database_is_reachable(app, client):
    app.dependency_overrides[get_db] = lambda: FakeSession(reachable=True)

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": "0.1.0", "environment": "test", "database": "ok"}


def test_health_when_database_is_down(app, client):
    app.dependency_overrides[get_db] = lambda: FakeSession(reachable=False)

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["database"] == "unavailable"
