"""Registration, login and profiles end to end through the API. Needs PostgreSQL, so skipped until
TEST_DATABASE_URL is set.

Note: these have not yet been run, because no database was available when they were written (P-35).
"""

import base64
import re

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.api.routes import auth as auth_routes
from app.core.security import hash_password
from app.db.session import get_db
from app.main import create_app
from app.models import AdminAction, Notification, OtpCode, RevokedToken, User
from app.models.enums import AccountStatus, AdminActionType, RejectionReason, UserRole
from app.services.storage import LocalStorage, get_storage

PDF = b"%PDF-1.4\nstudent id"
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 20
MENTEE_EMAIL = "23f1000999@ds.study.iitm.ac.in"
ALUMNI_EMAIL = "test.alumni@alumni.iitm.ac.in"


@pytest.fixture
def emails(monkeypatch):
    sent = []
    monkeypatch.setattr(auth_routes, "send_email", sent.append)
    return sent


@pytest.fixture
def api(db_session, tmp_path, emails):
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_storage] = lambda: LocalStorage(tmp_path)
    admin = User(full_name="Admin", email="admin.test@study.iitm.ac.in", role=UserRole.ADMIN, status=AccountStatus.VERIFIED,
                 password_hash=hash_password("admin-password"))
    db_session.add_all([admin])
    db_session.flush()
    with TestClient(app) as client:
        yield client


def last_code(emails) -> str:
    return re.search(r"code is (\d{6})", emails[-1].body).group(1)


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def register_mentee(api, **overrides):
    data = {
        "email": MENTEE_EMAIL, "full_name": "Test Mentee", "roll_number": "23f1000999", "password": "mentee-password",
        "academic_level": "BS_DEGREE", "primary": "JOB_CAREER", "secondary": "Tech / AI",
    } | overrides
    return api.post("/api/auth/register/mentee", data=data, files={"document": ("my id.pdf", PDF, "application/pdf")})


def make_verified_mentee(api, db_session, emails) -> str:
    assert register_mentee(api).status_code == 201
    token = api.post("/api/auth/register/mentee/verify", json={"email": MENTEE_EMAIL, "code": last_code(emails)}).json()["access_token"]
    db_session.scalar(select(User).where(User.email == MENTEE_EMAIL)).status = AccountStatus.VERIFIED
    db_session.flush()
    return token


# ---------- Mentee registration ----------

def test_mentee_signs_up_verifies_and_is_under_review(api, db_session, emails):
    response = register_mentee(api)
    assert response.status_code == 201
    assert response.json()["status"] == "PENDING_OTP"

    response = api.post("/api/auth/register/mentee/verify", json={"email": MENTEE_EMAIL, "code": last_code(emails)})
    assert response.status_code == 200
    user = response.json()["user"]
    assert user["status"] == "UNDER_REVIEW"
    assert user["profile"]["needs"] == [{"primary": "JOB_CAREER", "name": "Tech / AI", "is_primary": True}]
    assert user["profile"]["document"] == "my id.pdf"
    assert db_session.scalar(select(Notification).where(Notification.message == "New mentee registration: Test Mentee."))


def test_only_institute_emails_can_register(api):
    response = register_mentee(api, email="someone@gmail.com")
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_EMAIL"


def test_other_needs_must_be_described(api):
    response = register_mentee(api, primary="OTHER", secondary=None)
    assert response.json()["error"]["code"] == "DESCRIPTION_REQUIRED"
    assert register_mentee(api, primary="OTHER", other_description="Economics PhD").status_code == 201


def test_wrong_codes_run_out(api, emails):
    register_mentee(api)
    for left in (4, 3, 2, 1):
        response = api.post("/api/auth/register/mentee/verify", json={"email": MENTEE_EMAIL, "code": "000000" if last_code(emails) != "000000" else "111111"})
        assert response.json()["error"]["code"] == "OTP_INVALID"
        assert f"{left} " in response.json()["error"]["message"]
    response = api.post("/api/auth/register/mentee/verify", json={"email": MENTEE_EMAIL, "code": "000000" if last_code(emails) != "000000" else "111111"})
    assert response.status_code == 429


def test_a_new_code_needs_a_short_wait(api, db_session):
    register_mentee(api)
    response = api.post("/api/auth/otp/resend", json={"email": MENTEE_EMAIL})
    assert response.status_code == 429
    assert response.json()["error"]["code"] == "OTP_RESEND_TOO_SOON"


def test_signing_up_again_before_verifying_reuses_the_account(api, db_session):
    register_mentee(api)
    for otp in db_session.scalars(select(OtpCode)):  # skip the 30-second wait
        otp.created_at = otp.created_at.replace(year=otp.created_at.year - 1)
    db_session.flush()

    assert register_mentee(api, full_name="Renamed Mentee").status_code == 201
    users = db_session.scalars(select(User).where(User.email == MENTEE_EMAIL)).all()
    assert [u.full_name for u in users] == ["Renamed Mentee"]


def test_signing_up_again_at_once_keeps_the_code_already_sent(api, db_session, emails):
    """V-04: Back then Continue within 30 seconds saves the changes instead of refusing."""
    register_mentee(api)
    code = last_code(emails)

    response = register_mentee(api, full_name="Fixed Typo")
    assert response.status_code == 201
    assert len(emails) == 1  # no second email
    verified = api.post("/api/auth/register/mentee/verify", json={"email": MENTEE_EMAIL, "code": code})
    assert verified.json()["user"]["full_name"] == "Fixed Typo"


def test_a_rejected_re_upload_keeps_the_old_student_id(api, db_session, tmp_path):
    """V-02: the old file stays when the new upload is refused."""
    register_mentee(api)
    old = db_session.scalar(select(User).where(User.email == MENTEE_EMAIL)).documents[0]
    response = api.post(
        "/api/auth/register/mentee",
        data={"email": MENTEE_EMAIL, "full_name": "Test Mentee", "roll_number": "23f1000999", "password": "mentee-password",
              "academic_level": "BS_DEGREE", "primary": "JOB_CAREER", "secondary": "Tech / AI"},
        files={"document": ("notes.txt", b"plain text", "text/plain")},
    )
    assert response.json()["error"]["code"] == "INVALID_FILE_TYPE"
    assert (tmp_path / old.file_url).is_file()


def test_a_registered_email_or_roll_number_cant_be_reused(api, db_session, emails):
    make_verified_mentee(api, db_session, emails)
    assert register_mentee(api).json()["error"]["code"] == "EMAIL_TAKEN"
    response = register_mentee(api, email="24f9999999@ds.study.iitm.ac.in")
    assert response.json()["error"]["code"] == "ROLL_NUMBER_TAKEN"


# ---------- Mentor registration ----------

def mentor_body(code: str, **overrides) -> dict:
    return {
        "email": ALUMNI_EMAIL, "full_name": "Typed Alumni", "graduation_year": 2021,
        "password": "mentor-password", "current_role": "Engineer, Acme",
        "profile_url": "https://linkedin.com/in/test", "domains": ["Tech / AI", "Deep Learning"],
        "years_experience": 3, "industry": "Data Science", "otp": code,
    } | overrides


def test_mentor_signs_up_without_any_invite(api, db_session, emails):
    assert api.post("/api/auth/register/mentor/send-otp", json={"email": ALUMNI_EMAIL}).status_code == 200

    response = api.post("/api/auth/register/mentor", json=mentor_body(last_code(emails)))
    assert response.status_code == 201
    profile = response.json()["user"]["profile"]
    assert response.json()["user"]["status"] == "UNDER_REVIEW"
    assert response.json()["user"]["full_name"] == "Typed Alumni"
    assert profile["graduation_year"] == 2021 and profile["industry"] == "Data Science"
    assert profile["tags"] == ["Software", "Data science", "Programming"]  # from the domains (R-18)
    assert api.post("/api/auth/register/mentor/send-otp", json={"email": ALUMNI_EMAIL}).json()["error"]["code"] == "EMAIL_TAKEN"


def test_mentor_without_a_password_gets_a_temporary_one(api, emails):
    api.post("/api/auth/register/mentor/send-otp", json={"email": ALUMNI_EMAIL})
    body = mentor_body(last_code(emails))
    del body["password"]
    response = api.post("/api/auth/register/mentor", json=body)
    assert response.json()["user"]["must_change_password"] is True
    temporary = emails[-1].body.split("choose your own:\n\n")[1].split("\n")[0]
    assert api.post("/api/auth/login", json={"email": ALUMNI_EMAIL, "password": temporary}).status_code == 200


# ---------- Login and passwords ----------

def test_logout_ends_only_that_token(api, db_session, emails):
    first = make_verified_mentee(api, db_session, emails)
    second = api.post("/api/auth/login", json={"email": MENTEE_EMAIL, "password": "mentee-password"}).json()["access_token"]
    assert api.get("/api/auth/me", headers=auth(first)).status_code == 200

    assert api.post("/api/auth/logout", headers=auth(first)).status_code == 204
    assert api.post("/api/auth/logout", headers=auth(first)).status_code == 204  # logging out twice is fine
    rejected = api.get("/api/auth/me", headers=auth(first))
    assert (rejected.status_code, rejected.json()["error"]["code"]) == (401, "INVALID_TOKEN")
    assert api.get("/api/auth/me", headers=auth(second)).status_code == 200  # the other device stays logged in
    assert db_session.scalar(select(RevokedToken).where(RevokedToken.jti.isnot(None))) is not None

    assert api.post("/api/auth/logout", headers=auth("not.a.token")).status_code == 204  # nothing stored for a forged token
    assert len(db_session.scalars(select(RevokedToken)).all()) == 1


def test_login_rules(api, db_session, emails):
    assert api.post("/api/auth/login", json={"email": "admin.test@study.iitm.ac.in", "password": "wrong"}).status_code == 401
    assert api.post("/api/auth/login", json={"email": "nobody@x.co", "password": "whatever"}).status_code == 401
    register_mentee(api)
    pending = api.post("/api/auth/login", json={"email": MENTEE_EMAIL, "password": "mentee-password"})
    assert pending.json()["error"]["code"] == "EMAIL_NOT_VERIFIED"


def test_restricted_accounts_are_refused_with_the_reason(api, db_session, emails):
    make_verified_mentee(api, db_session, emails)
    user = db_session.scalar(select(User).where(User.email == MENTEE_EMAIL))
    admin = db_session.scalar(select(User).where(User.role == UserRole.ADMIN))
    user.status = AccountStatus.RESTRICTED
    db_session.add(AdminAction(admin=admin, target_user=user, action=AdminActionType.RESTRICT,
                               reason=RejectionReason.OTHER, feedback="Missed sessions."))
    db_session.flush()

    response = api.post("/api/auth/login", json={"email": MENTEE_EMAIL, "password": "mentee-password"})
    assert response.status_code == 403
    assert response.json()["error"]["message"] == "This account is restricted. Missed sessions."


def test_changing_the_password_ends_old_sessions(api, db_session, emails):
    old_token = make_verified_mentee(api, db_session, emails)
    response = api.post("/api/auth/change-password", headers=auth(old_token),
                        json={"current_password": "mentee-password", "new_password": "new-password-1"})
    assert response.status_code == 200
    assert api.get("/api/auth/me", headers=auth(old_token)).status_code == 401
    assert api.get("/api/auth/me", headers=auth(response.json()["access_token"])).status_code == 200


# ---------- Profiles ----------

def test_mentee_edits_profile_and_photo(api, db_session, emails):
    token = make_verified_mentee(api, db_session, emails)
    photo = f"data:image/png;base64,{base64.b64encode(PNG).decode()}"
    response = api.patch("/api/me/profile", headers=auth(token), json={
        "full_name": "New Name", "photo": photo,
        "profile": {"interests": ["Software", "PhD"], "about": "Hello", "needs": [{"primary": "SKILL_ACQUISITION", "name": "Deep Learning", "is_primary": True}]},
    })
    assert response.status_code == 200
    user = response.json()
    assert user["full_name"] == "New Name" and user["photo"].endswith(".png")
    assert user["profile"]["interests"] == ["Software", "PhD"]
    assert api.get(user["photo"].split("testserver")[1]).status_code == 200

    bad = api.patch("/api/me/profile", headers=auth(token), json={"profile": {"interests": ["Cooking"]}})
    assert bad.json()["error"]["code"] == "INVALID_TAG"


def test_switching_to_other_queues_a_manual_pairing_and_back_clears_the_text(api, db_session, emails):
    """V-18."""
    from app.models import Escalation

    token = make_verified_mentee(api, db_session, emails)
    other = {"needs": [{"primary": "OTHER", "name": "Other", "is_primary": True}], "other_description": "Quant finance"}
    assert api.patch("/api/me/profile", headers=auth(token), json={"profile": other}).status_code == 200
    user = db_session.scalar(select(User).where(User.email == MENTEE_EMAIL))
    assert db_session.scalar(select(Escalation).where(Escalation.mentee_id == user.id)).reason == "Needs manual matching"

    back = {"needs": [{"primary": "JOB_CAREER", "name": "Product", "is_primary": True}]}
    response = api.patch("/api/me/profile", headers=auth(token), json={"profile": back})
    assert response.json()["profile"]["other_description"] == ""


def test_rejected_mentee_can_resubmit(api, db_session, emails):
    token = make_verified_mentee(api, db_session, emails)
    db_session.scalar(select(User).where(User.email == MENTEE_EMAIL)).status = AccountStatus.REJECTED
    db_session.flush()

    upload = api.post("/api/me/documents", headers=auth(token), files={"file": ("clear id.png", PNG, "image/png")})
    assert upload.status_code == 201
    response = api.post("/api/me/resubmit", headers=auth(token))
    assert response.json()["status"] == "UNDER_REVIEW"
    assert api.post("/api/me/resubmit", headers=auth(token)).status_code == 409


def test_documents_change_only_while_rejected(api, db_session, emails, tmp_path):
    """Issue #11: replace a document after a rejection; nothing changes before or after review."""
    token = make_verified_mentee(api, db_session, emails)
    mentee = db_session.scalar(select(User).where(User.email == MENTEE_EMAIL))
    [old] = api.get("/api/me/documents", headers=auth(token)).json()
    png = {"file": ("clear id.png", PNG, "image/png")}

    assert api.post("/api/me/documents", headers=auth(token), files=png).json()["error"]["code"] == "NOT_REJECTED"
    assert api.delete(f"/api/me/documents/{old['id']}", headers=auth(token)).json()["error"]["code"] == "NOT_REJECTED"

    mentee.status = AccountStatus.REJECTED
    db_session.flush()
    last = api.delete(f"/api/me/documents/{old['id']}", headers=auth(token))
    assert last.json()["error"]["code"] == "LAST_DOCUMENT"  # an admin needs something to review
    new = api.post("/api/me/documents", headers=auth(token), files=png).json()
    old_file = tmp_path / next(d.file_url for d in mentee.documents if str(d.id) == old["id"])
    assert old_file.exists()
    assert api.delete(f"/api/me/documents/{old['id']}", headers=auth(token)).status_code == 204
    assert [d["id"] for d in api.get("/api/me/documents", headers=auth(token)).json()] == [new["id"]]
    assert not old_file.exists()
    assert api.post("/api/me/resubmit", headers=auth(token)).json()["status"] == "UNDER_REVIEW"
    assert api.post("/api/me/documents", headers=auth(token), files=png).json()["error"]["code"] == "NOT_REJECTED"


def test_owners_open_their_own_documents_only_when_reviewed(api, db_session, emails):
    """Issue #11: a verified (or rejected) owner can open their document; nobody else but an admin can."""
    assert register_mentee(api).status_code == 201
    token = api.post("/api/auth/register/mentee/verify", json={"email": MENTEE_EMAIL, "code": last_code(emails)}).json()["access_token"]
    mentee = db_session.scalar(select(User).where(User.email == MENTEE_EMAIL))
    document_id = mentee.documents[0].id
    link = f"/api/files/documents/{document_id}/link"

    assert api.get(link, headers=auth(token)).json()["error"]["code"] == "ACCOUNT_NOT_VERIFIED"  # under review
    mentee.status = AccountStatus.VERIFIED
    db_session.flush()
    url = api.get(link, headers=auth(token)).json()["url"]
    assert api.get(url.split("testserver")[1]).content == PDF

    register_mentee(api, email="23f1000998@ds.study.iitm.ac.in", roll_number="23f1000998")
    other = api.post("/api/auth/register/mentee/verify", json={"email": "23f1000998@ds.study.iitm.ac.in", "code": last_code(emails)}).json()["access_token"]
    db_session.scalar(select(User).where(User.email == "23f1000998@ds.study.iitm.ac.in")).status = AccountStatus.VERIFIED
    db_session.flush()
    assert api.get(link, headers=auth(other)).json()["error"]["code"] == "NOT_FOUND"
    assert api.delete(f"/api/me/documents/{document_id}", headers=auth(other)).json()["error"]["code"] == "NOT_FOUND"


def test_admin_opens_a_document_through_a_signed_link(api, db_session, emails):
    register_mentee(api)
    admin_token = api.post("/api/auth/login", json={"email": "admin.test@study.iitm.ac.in", "password": "admin-password"}).json()["access_token"]
    document = db_session.scalar(select(User).where(User.email == MENTEE_EMAIL)).documents[0]

    link = api.get(f"/api/files/documents/{document.id}/link", headers=auth(admin_token)).json()["url"]
    response = api.get(link.split("testserver")[1])
    assert response.status_code == 200 and response.content == PDF
