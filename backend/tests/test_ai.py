"""Focused tests for the AI wrapper, character limits and role checks."""

import asyncio
import uuid
from datetime import timedelta

import httpx
import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.errors import AppError
from app.core.tokens import create_access_token
from app.db.session import get_db
from app.main import create_app
from app.models import MenteeProfile, MentorProfile, Mentorship, RevokedToken, User
from app.models.enums import AcademicLevel, AccountStatus, MentorshipStatus, UserRole
from app.schemas.ai import AgendaIn, AgendaOut, DraftRequestIn, DraftRequestOut
from app.services import ai, ai_service


class FakeScalars:
    def __init__(self, rows):
        self.rows = rows

    def all(self):
        return self.rows

    def __iter__(self):
        return iter(self.rows)


class FakeSession:
    def __init__(self, objects):
        self.objects = objects

    def get(self, model, object_id):
        return self.objects.get((model, object_id))

    def scalars(self, query):
        return FakeScalars([])


def test_structured_json_uses_the_provider_and_schema(monkeypatch):
    class Response:
        def raise_for_status(self):
            pass

        def json(self):
            return {
                "choices": [
                    {
                        "message": {
                            "content": '{"draft_message":"Hello","match_reasons":["A","B"]}'
                        }
                    }
                ]
            }

    class Client:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def post(self, url, **kwargs):
            assert url == "https://example.test/v1/chat/completions"
            assert kwargs["headers"]["Authorization"] == "Bearer test"
            assert kwargs["json"]["model"] == "gpt-5.4-nano"
            assert "response_format" not in kwargs["json"]
            return Response()

    monkeypatch.setattr(ai_service.httpx, "AsyncClient", Client)
    monkeypatch.setattr(
        ai_service,
        "get_settings",
        lambda: Settings(
            aipipe_token="test",
            aipipe_base_url="https://example.test/v1",
            aipipe_model="gpt-5.4-nano",
            ai_timeout_seconds=1,
        ),
    )

    result = asyncio.run(
        ai_service.generate_structured_json("system", "user", DraftRequestOut)
    )

    assert result.draft_message == "Hello"


def test_provider_failure_becomes_503(monkeypatch):
    class Client:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def post(self, url, **kwargs):
            raise httpx.ConnectError("provider failed")

    monkeypatch.setattr(ai_service.httpx, "AsyncClient", Client)
    monkeypatch.setattr(
        ai_service,
        "get_settings",
        lambda: Settings(
            aipipe_token="test",
            aipipe_base_url="https://example.test/v1",
            aipipe_model="gpt-5.4-nano",
            ai_timeout_seconds=1,
        ),
    )

    with pytest.raises(AppError) as raised:
        asyncio.run(ai_service.generate_structured_json("system", "user", DraftRequestOut))

    assert (raised.value.status_code, raised.value.code) == (503, "AI_SERVICE_UNAVAILABLE")


def test_aipipe_settings_load_from_environment(monkeypatch):
    monkeypatch.setenv("AIPIPE_TOKEN", "test-token")
    monkeypatch.setenv("AIPIPE_BASE_URL", "https://aipipe.org/openai/v1")
    monkeypatch.setenv("AIPIPE_MODEL", "gpt-5.4-nano")

    settings = Settings()

    assert settings.aipipe_token == "test-token"
    assert settings.aipipe_base_url == "https://aipipe.org/openai/v1"
    assert settings.aipipe_model == "gpt-5.4-nano"


def test_draft_request_truncates_to_200_characters(monkeypatch):
    mentee_id = uuid.uuid4()
    mentor_id = uuid.uuid4()
    mentee = MenteeProfile(
        user_id=mentee_id,
        roll_number="21f1000000",
        academic_level=AcademicLevel.BS_DEGREE,
        needs=[],
    )
    mentor = MentorProfile(
        user_id=mentor_id,
        graduation_year=2020,
        current_position="Engineer",
        years_experience=5,
        capacity=1,
        domains=[],
        tags=[],
        user=User(
            id=mentor_id,
            full_name="Mentor",
            email="mentor@example.com",
            role=UserRole.MENTOR,
            status=AccountStatus.VERIFIED,
        ),
    )
    session = FakeSession(
        {
            (MenteeProfile, mentee_id): mentee,
            (MentorProfile, mentor_id): mentor,
        }
    )
    user = User(id=mentee_id, role=UserRole.MENTEE, status=AccountStatus.VERIFIED)

    async def fake_generate(system, prompt, schema):
        return DraftRequestOut(
            draft_message="x" * 220,
            match_reasons=["Reason one", "Reason two"],
        )

    monkeypatch.setattr(ai, "generate_structured_json", fake_generate)
    result = asyncio.run(
        ai.draft_request(session, user, DraftRequestIn(mentor_id=mentor_id))
    )

    assert len(result.draft_message) == 200


def test_draft_agenda_truncates_to_2000_characters(monkeypatch):
    mentor_id = uuid.uuid4()
    mentee_id = uuid.uuid4()
    mentorship_id = uuid.uuid4()
    mentorship = Mentorship(
        id=mentorship_id,
        mentee_id=mentee_id,
        mentor_id=mentor_id,
        status=MentorshipStatus.ACTIVE,
    )
    mentee = MenteeProfile(
        user_id=mentee_id,
        roll_number="21f1000001",
        academic_level=AcademicLevel.BS_DEGREE,
        needs=[],
    )
    session = FakeSession(
        {
            (Mentorship, mentorship_id): mentorship,
            (MenteeProfile, mentee_id): mentee,
        }
    )
    user = User(id=mentor_id, role=UserRole.MENTOR, status=AccountStatus.VERIFIED)

    async def fake_generate(system, prompt, schema):
        return AgendaOut(agenda="x" * 2200)

    monkeypatch.setattr(ai, "generate_structured_json", fake_generate)
    result = asyncio.run(
        ai.draft_agenda(session, user, AgendaIn(mentorship_id=mentorship_id, topic="Mock interview"))
    )

    assert len(result.agenda) == 2000


class AuthSession:
    def __init__(self, user):
        self.user = user

    def get(self, model, object_id):
        if model is User and object_id == self.user.id:
            return self.user
        if model is RevokedToken:
            return None
        return None


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("post", "/api/ai/mentor/draft-agenda", {"mentorship_id": str(uuid.uuid4()), "topic": "Interview"}),
        ("get", "/api/ai/admin/insights", None),
    ],
)
def test_mentee_cannot_use_mentor_or_admin_ai_routes(method, path, body):
    user = User(
        id=uuid.uuid4(),
        full_name="Mentee",
        email="mentee@example.com",
        password_hash="scrypt$x",
        role=UserRole.MENTEE,
        status=AccountStatus.VERIFIED,
    )
    token, _ = create_access_token(user.id, user.password_hash, timedelta(hours=1))
    app = create_app()
    app.dependency_overrides[get_db] = lambda: AuthSession(user)

    with TestClient(app) as client:
        response = client.request(
            method,
            path,
            json=body,
            headers={"Authorization": f"Bearer {token}"},
        )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"
