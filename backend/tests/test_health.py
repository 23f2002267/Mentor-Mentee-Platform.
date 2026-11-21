"""GET /api/health, and which browser origins may call the API (CORS)."""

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


def test_frontend_origin_is_allowed(client):
    response = client.options(
        "/api/health",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"},
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_other_origins_are_not_allowed(client):
    response = client.options(
        "/api/health",
        headers={"Origin": "https://example.com", "Access-Control-Request-Method": "GET"},
    )

    assert "access-control-allow-origin" not in response.headers
