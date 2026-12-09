"""Login checks and request validation, through the real API, without a database.

These requests are refused before any database query, so no PostgreSQL is needed.
"""

import base64
import time
import uuid
from datetime import timedelta

import pytest

from app.core.tokens import create_access_token, sign_document_link
from app.models import User
from app.services import profiles
from app.services.storage import LocalStorage, get_storage

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 20


def field_names(response) -> set[str]:
    return {item["field"] for item in response.json()["error"]["details"]}


@pytest.mark.parametrize("path", ["/api/auth/me", "/api/me/documents"])
def test_protected_endpoints_need_a_token(client, path):
    response = client.get(path)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "NOT_AUTHENTICATED"


def test_a_forged_token_is_refused(client):
    response = client.get("/api/auth/me", headers={"Authorization": "Bearer not.a.token"})

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INVALID_TOKEN"


def test_an_expired_token_is_refused(client):
    token, _ = create_access_token(uuid.uuid4(), "scrypt$x", timedelta(seconds=-5))

    response = client.patch("/api/me/profile", json={}, headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "TOKEN_EXPIRED"


def test_logout_always_succeeds(client):
    assert client.post("/api/auth/logout").status_code == 204


def test_login_needs_a_valid_email_and_a_password(client):
    response = client.post("/api/auth/login", json={"email": "not-an-email", "password": ""})

    assert response.status_code == 422
    assert field_names(response) == {"email", "password"}


def test_mentor_registration_checks_every_field(client):
    response = client.post(
        "/api/auth/register/mentor",
        json={
            "email": "neha.menon@alumni.iitm.ac.in",
            "full_name": " ",
            "graduation_year": 2999,
            "password": "short",
            "current_role": " ",
            "profile_url": "linkedin.com/in/neha",
            "domains": [],
            "years_experience": -1,
            "otp": "12ab56",
        },
    )

    assert response.status_code == 422
    assert field_names(response) == {
        "full_name", "graduation_year", "password", "current_role", "profile_url", "domains", "years_experience", "otp"
    }


def test_mentee_registration_needs_its_form_fields_and_student_id(client):
    response = client.post("/api/auth/register/mentee", data={"email": "21f1@ds.study.iitm.ac.in", "password": "short"})

    assert response.status_code == 422
    assert {"full_name", "roll_number", "password", "academic_level", "primary", "document"} <= field_names(response)


def test_verify_needs_a_six_digit_code(client):
    response = client.post("/api/auth/register/mentee/verify", json={"email": "a@ds.study.iitm.ac.in", "code": "12345"})

    assert response.status_code == 422
    assert field_names(response) == {"code"}


def test_admin_document_links_need_a_token(client):
    assert client.get(f"/api/files/documents/{uuid.uuid4()}/link").status_code == 401


def test_a_forged_document_link_is_refused(client):
    document_id = uuid.uuid4()
    expires = int(time.time()) + 60

    response = client.get(f"/api/files/documents/{document_id}", params={"expires": expires, "signature": "forged"})

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "LINK_EXPIRED"
    expired = int(time.time()) - 1
    response = client.get(
        f"/api/files/documents/{document_id}",
        params={"expires": expired, "signature": sign_document_link(document_id, expired)},
    )
    assert response.status_code == 403


def test_photos_are_served_publicly_by_their_random_name(app, client, tmp_path):
    storage = LocalStorage(tmp_path)
    app.dependency_overrides[get_storage] = lambda: storage
    name = "0123456789abcdef0123456789abcdef.png"
    storage.save(f"photos/{name}", PNG)

    response = client.get(f"/api/files/photos/{name}")

    assert response.status_code == 200
    assert response.content == PNG
    assert response.headers["content-type"] == "image/png"
    assert response.headers["x-content-type-options"] == "nosniff"


@pytest.mark.parametrize("name", ["missing00000000000000000000000000.png", "..%2Fsecret.png", "abc.png", "0123456789abcdef0123456789abcdef.exe"])
def test_unknown_or_odd_photo_names_are_not_found(app, client, tmp_path, name):
    app.dependency_overrides[get_storage] = lambda: LocalStorage(tmp_path)

    assert client.get(f"/api/files/photos/{name}").status_code == 404


class FakeSession:
    """Stands in for the database session; can be told to fail when saving."""

    def __init__(self, fail: bool = False) -> None:
        self.fail = fail

    def commit(self) -> None:
        if self.fail:
            raise RuntimeError("database unavailable")


def test_photo_changes_follow_the_frontend_rules(tmp_path):
    from app.models.enums import UserRole
    from app.schemas.profiles import ProfileUpdateIn

    storage = LocalStorage(tmp_path)
    user = User(role=UserRole.MENTEE)
    new_photo = f"data:image/png;base64,{base64.b64encode(PNG).decode()}"

    def change(photo, session=None):
        profiles.update_profile(session or FakeSession(), storage, user, ProfileUpdateIn(photo=photo))

    change(new_photo)
    first = user.photo_url
    assert first and storage.exists(first)

    change("http://localhost:8000/api/files/photos/whatever.png")
    assert user.photo_url == first  # the link sent back unchanged keeps the photo

    change(new_photo)
    assert user.photo_url != first and not storage.exists(first)  # a new photo replaces the old file

    second = user.photo_url
    change(None)
    assert user.photo_url is None and not storage.exists(second)


def test_a_failed_save_keeps_the_old_photo_file(tmp_path):
    """V-14: the old file is deleted only after the change is saved, and a new file is cleaned up on failure."""
    from app.models.enums import UserRole
    from app.schemas.profiles import ProfileUpdateIn

    storage = LocalStorage(tmp_path)
    storage.save("photos/old.png", PNG)
    user = User(role=UserRole.MENTEE, photo_url="photos/old.png")

    with pytest.raises(RuntimeError):
        profiles.update_profile(
            FakeSession(fail=True), storage, user,
            ProfileUpdateIn(photo=f"data:image/png;base64,{base64.b64encode(PNG).decode()}"),
        )

    assert storage.exists("photos/old.png")
    assert [p.name for p in (tmp_path / "photos").iterdir()] == ["old.png"]  # the new upload was removed


def test_profile_changes_are_checked_per_role():
    from fastapi.exceptions import RequestValidationError

    from app.schemas.profiles import MentorProfileChanges

    with pytest.raises(RequestValidationError) as error:
        profiles._validate_profile(MentorProfileChanges, {"years_experience": -2, "profile_url": "nope"})
    locations = {tuple(item["loc"]) for item in error.value.errors()}
    assert locations == {("body", "profile", "years_experience"), ("body", "profile", "profile_url")}

    # A mentee's page saving to a mentor account (a second login in another tab) is refused, not half-applied.
    with pytest.raises(RequestValidationError) as error:
        profiles._validate_profile(MentorProfileChanges, {"about": "Hi", "academic_level": "FOUNDATION", "interests": []})
    assert {tuple(item["loc"]) for item in error.value.errors()} == {("body", "profile", "academic_level"), ("body", "profile", "interests")}
