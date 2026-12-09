"""The admin desk, mentor directory, mentor requests and sessions end to end, on the demo data.

Needs PostgreSQL: tests/conftest.py starts the bundled one unless TEST_DATABASE_URL is set.
"""

from contextlib import contextmanager
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event, select

from app.api.routes import admin as admin_routes
from app.core.security import hash_password
from app.core.tokens import create_access_token
from app.db.session import get_db
from app.main import create_app
from app.models import (
    AdminAction, Escalation, GuidanceCategory, MenteeGuidanceNeed, MenteeProfile, Mentorship, MentorshipSession, Notification,
    SessionFeedback, SessionLog, Tag, User,
)
from app.models.common import utcnow
from app.models.enums import (
    AcademicLevel, AccountStatus, EscalationStatus, MentorLogCategory, MentorshipStatus, PrimaryCategory, Sentiment, SessionStatus, UserRole,
)
from app.services import sessions as sessions_service
from tests.demo_data import build_demo_data
from app.services.storage import LocalStorage, get_storage


@pytest.fixture
def demo(db_session):
    categories = {(c.primary_category, c.name): c for c in db_session.scalars(select(GuidanceCategory))}
    tags = {t.name: t for t in db_session.scalars(select(Tag))}
    data = build_demo_data(categories, tags, hash_password("demo-password"))
    db_session.add_all(data.all_objects())
    db_session.flush()
    return data


@pytest.fixture
def api(db_session, demo, tmp_path, monkeypatch):
    monkeypatch.setattr(admin_routes, "send_email", lambda email: None)
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_storage] = lambda: LocalStorage(tmp_path)
    with TestClient(app) as client:
        yield client


def user(db_session, email: str) -> User:
    return db_session.scalar(select(User).where(User.email == email))


def login_as(db_session, email: str) -> dict:
    account = user(db_session, email)
    token, _ = create_access_token(account.id, account.password_hash, timedelta(hours=1))
    return {"Authorization": f"Bearer {token}"}


PRIYA, TANVI, DEV, NEEL, ADITI = (
    "21f1000123@ds.study.iitm.ac.in", "22f1000311@ds.study.iitm.ac.in", "22f1000733@ds.study.iitm.ac.in",
    "23f1000289@ds.study.iitm.ac.in", "24f1000111@ds.study.iitm.ac.in",
)
RAHUL, MEERA, DIVYA, ISHAAN, POOJA, ROHAN = (
    "rahul.v@alumni.iitm.ac.in", "meera.j@alumni.iitm.ac.in", "divya.m@alumni.iitm.ac.in",
    "ishaan.k@alumni.iitm.ac.in", "pooja.r@alumni.iitm.ac.in", "rohan.d@alumni.iitm.ac.in",
)
ADMIN = "admin@study.iitm.ac.in"


# ---------- Directory (S1-7) ----------

def test_directory_lists_mentors_with_room_best_match_first(api, db_session):
    cards = api.get("/api/mentors", headers=login_as(db_session, TANVI)).json()

    names = [card["full_name"] for card in cards]
    assert "Rahul Verma" not in names  # full: one active mentee, capacity 1
    assert len(names) == 7
    assert cards[0]["full_name"] == "Meera Joshi" and cards[0]["match_percent"] == 98
    assert "email" not in str(cards) and "linkedin" not in str(cards)  # no contact details before a match


def test_directory_filters_and_search(api, db_session):
    headers = login_as(db_session, TANVI)
    assert [c["full_name"] for c in api.get("/api/mentors", params={"tags": ["Masters"]}, headers=headers).json()] == ["Lakshmi Pillai"]
    assert [c["full_name"] for c in api.get("/api/mentors", params={"q": "ishaan"}, headers=headers).json()] == ["Ishaan Kulkarni"]


def test_unverified_mentees_cant_browse(api, db_session):
    response = api.get("/api/mentors", headers=login_as(db_session, ADITI))
    assert response.json()["error"]["code"] == "ACCOUNT_NOT_VERIFIED"


# ---------- Requests (S1-8) ----------

def send(api, db_session, mentee: str, mentor: str):
    return api.post("/api/mentorship-requests", headers=login_as(db_session, mentee),
                    json={"mentor_id": str(user(db_session, mentor).id), "message": "Please mentor me."})


def test_request_rules(api, db_session):
    assert send(api, db_session, PRIYA, MEERA).json()["error"]["code"] == "ALREADY_MATCHED"
    assert send(api, db_session, TANVI, MEERA).json()["error"]["code"] == "ALREADY_REQUESTED"
    assert send(api, db_session, TANVI, ISHAAN).status_code == 201  # third open request
    assert send(api, db_session, TANVI, POOJA).json()["error"]["code"] == "TOO_MANY_REQUESTS"
    assert send(api, db_session, DEV, RAHUL).json()["error"]["code"] == "MENTOR_AT_CAPACITY"


def test_accepting_starts_the_mentorship_and_tidies_up(api, db_session):
    send(api, db_session, DEV, MEERA)  # will be declined automatically when Meera fills up
    incoming = api.get("/api/mentorship-requests", headers=login_as(db_session, MEERA)).json()
    tanvi_request = next(r for r in incoming if r["mentee"]["full_name"] == "Tanvi Gupta")
    assert tanvi_request["mentee"]["profile"]["needs"][0]["name"] == "Deep Learning"

    response = api.post(f"/api/mentorship-requests/{tanvi_request['id']}/accept", headers=login_as(db_session, MEERA))
    assert response.json()["status"] == "ACTIVE"

    statuses = {m.mentor.user.full_name: m.status for m in db_session.scalars(select(Mentorship).where(Mentorship.mentee_id == user(db_session, TANVI).id))}
    assert statuses == {"Meera Joshi": MentorshipStatus.ACTIVE, "Divya Menon": MentorshipStatus.WITHDRAWN}
    dev_request = db_session.scalar(select(Mentorship).where(Mentorship.mentee_id == user(db_session, DEV).id))
    assert dev_request.status == MentorshipStatus.DECLINED
    assert db_session.scalar(select(Notification).where(Notification.message == "Meera Joshi is no longer available. Try another mentor."))


def test_accepting_closes_the_mentees_stalled_request(api, db_session):
    send(api, db_session, NEEL, ISHAAN)
    [request] = api.get("/api/mentorship-requests", headers=login_as(db_session, ISHAAN)).json()
    api.post(f"/api/mentorship-requests/{request['id']}/accept", headers=login_as(db_session, ISHAAN))

    escalation = db_session.scalar(select(Escalation).where(Escalation.mentee_id == user(db_session, NEEL).id))
    assert escalation.status == EscalationStatus.RESOLVED


def test_declining_and_withdrawing(api, db_session):
    requests = api.get("/api/mentorship-requests", headers=login_as(db_session, TANVI)).json()
    to_divya = next(r for r in requests if r["mentor"]["full_name"] == "Divya Menon")
    to_meera = next(r for r in requests if r["mentor"]["full_name"] == "Meera Joshi")

    assert api.post(f"/api/mentorship-requests/{to_divya['id']}/decline", headers=login_as(db_session, DIVYA)).json()["status"] == "DECLINED"
    assert db_session.scalar(select(Notification).where(Notification.message == "Divya Menon rejected Tanvi Gupta's mentoring request."))
    assert api.post(f"/api/mentorship-requests/{to_meera['id']}/withdraw", headers=login_as(db_session, TANVI)).json()["status"] == "WITHDRAWN"
    again = api.post(f"/api/mentorship-requests/{to_meera['id']}/withdraw", headers=login_as(db_session, TANVI))
    assert again.json()["error"]["code"] == "REQUEST_CLOSED"
    # Mentors can't answer someone else's requests.
    assert api.post(f"/api/mentorship-requests/{to_meera['id']}/accept", headers=login_as(db_session, DIVYA)).status_code == 404


# ---------- Admin desk (S1-6) ----------

def test_admin_lists_and_details(api, db_session):
    headers = login_as(db_session, ADMIN)
    pending = api.get("/api/admin/users", params={"role": "MENTOR", "status": "UNDER_REVIEW"}, headers=headers).json()
    assert {row["full_name"] for row in pending} == {"Rohan Das", "Aisha Khan", "Nikhil Rao"}

    mentees = api.get("/api/admin/users", params={"role": "MENTEE", "q": "priya"}, headers=headers).json()
    assert mentees[0]["mentor_name"] == "Rahul Verma" and mentees[0]["completed_sessions"] == 3

    detail = api.get(f"/api/admin/users/{user(db_session, RAHUL).id}", headers=headers).json()
    assert detail["mentorships"][0]["counterpart_name"] == "Priya Sharma"
    assert detail["mentorships"][0]["meeting_count"] == 3
    assert detail["documents"][0]["original_filename"] == "alumni_id.pdf"


def test_admin_decisions(api, db_session):
    headers = login_as(db_session, ADMIN)
    rohan = user(db_session, ROHAN)
    assert api.post(f"/api/admin/users/{rohan.id}/approve", headers=headers).json()["status"] == "VERIFIED"
    assert api.post(f"/api/admin/users/{rohan.id}/approve", headers=headers).json()["error"]["code"] == "INVALID_STATUS"

    aditi = user(db_session, ADITI)
    rejected = api.post(f"/api/admin/users/{aditi.id}/reject", headers=headers, json={"reason": "Invalid proof", "feedback": "Blurry scan."}).json()
    assert rejected["status"] == "REJECTED"
    assert rejected["review_feedback"] == {"reason": "Invalid proof", "feedback": "Blurry scan."}

    priya = user(db_session, PRIYA)
    api.post(f"/api/admin/users/{priya.id}/restrict", headers=headers, json={"reason": "Other", "feedback": "Missed sessions."})
    assert api.get("/api/auth/me", headers=login_as(db_session, PRIYA)).json()["error"]["code"] == "ACCOUNT_RESTRICTED"
    assert api.post(f"/api/admin/users/{priya.id}/lift-restriction", headers=headers).json()["status"] == "VERIFIED"
    assert len(db_session.scalars(select(AdminAction).where(AdminAction.target_user_id == priya.id)).all()) == 2


def test_restricting_a_mentor_declines_their_open_requests(api, db_session):
    """V-13."""
    meera = user(db_session, MEERA)
    api.post(f"/api/admin/users/{meera.id}/restrict", headers=login_as(db_session, ADMIN),
             json={"reason": "Other", "feedback": "Inactive."})

    tanvi_request = db_session.scalar(select(Mentorship).where(Mentorship.mentor_id == meera.id))
    assert tanvi_request.status == MentorshipStatus.DECLINED
    assert db_session.scalar(select(Notification).where(Notification.message == "Meera Joshi is no longer available. Try another mentor."))


def test_restricting_a_mentee_withdraws_their_requests(api, db_session):
    """V-13."""
    tanvi = user(db_session, TANVI)
    api.post(f"/api/admin/users/{tanvi.id}/restrict", headers=login_as(db_session, ADMIN),
             json={"reason": "Other", "feedback": "Spam requests."})

    statuses = {m.status for m in db_session.scalars(select(Mentorship).where(Mentorship.mentee_id == tanvi.id))}
    assert statuses == {MentorshipStatus.WITHDRAWN}


def test_approving_an_other_need_opens_a_manual_matching_request(api, db_session):
    other = db_session.scalar(select(GuidanceCategory).where(GuidanceCategory.primary_category == PrimaryCategory.OTHER))
    mentee = User(full_name="Other Need", email="24f7777777@ds.study.iitm.ac.in", role=UserRole.MENTEE, status=AccountStatus.UNDER_REVIEW)
    mentee.mentee_profile = MenteeProfile(roll_number="24f7777777", academic_level=AcademicLevel.BS_DEGREE,
                                          other_description="Quant finance roles.",
                                          needs=[MenteeGuidanceNeed(category=other, is_primary=True)])
    db_session.add(mentee)
    db_session.flush()

    api.post(f"/api/admin/users/{mentee.id}/approve", headers=login_as(db_session, ADMIN))

    escalation = db_session.scalar(select(Escalation).where(Escalation.mentee_id == mentee.id))
    assert escalation.reason == "Needs manual matching" and escalation.message == "Quant finance roles."


def test_only_admins_reach_the_desk(api, db_session):
    response = api.get("/api/admin/users", params={"role": "MENTOR"}, headers=login_as(db_session, RAHUL))
    assert response.json()["error"]["code"] == "FORBIDDEN"


# ---------- Contact details (S1-9) ----------

def test_contact_details_appear_only_for_an_active_match(api, db_session):
    [match] = api.get("/api/me/mentorships", headers=login_as(db_session, PRIYA)).json()
    assert match["mentor"]["full_name"] == "Rahul Verma"
    assert match["contact"] == {"email": RAHUL, "profile_url": "https://linkedin.com/in/rahulv", "roll_number": None}

    [mentee] = api.get("/api/me/mentorships", headers=login_as(db_session, RAHUL)).json()
    assert mentee["contact"]["roll_number"] == "21f1000123"
    assert api.get("/api/me/mentorships", headers=login_as(db_session, TANVI)).json() == []  # requests only


# ---------- Manual pairing (S1-10) ----------

def test_ask_admin_rules(api, db_session):
    body = {"topic": "Product design", "message": "Please help."}
    assert api.post("/api/mentorship-requests/ask-admin", headers=login_as(db_session, PRIYA), json=body).json()["error"]["code"] == "ALREADY_MATCHED"
    assert api.post("/api/mentorship-requests/ask-admin", headers=login_as(db_session, TANVI), json=body).json()["error"]["code"] == "OPEN_REQUESTS_EXIST"
    assert api.post("/api/mentorship-requests/ask-admin", headers=login_as(db_session, NEEL), json=body).json()["error"]["code"] == "ALREADY_WAITING"

    isha_email = "21f1000518@ds.study.iitm.ac.in"  # Isha is matched; end that to get a mentee with nothing open
    isha = user(db_session, isha_email)
    db_session.scalar(select(Mentorship).where(Mentorship.mentee_id == isha.id)).status = MentorshipStatus.ENDED
    db_session.flush()
    isha_headers = login_as(db_session, isha_email)
    assert api.get("/api/auth/me", headers=isha_headers).json()["profile"]["waiting_for_admin"] is False
    assert api.post("/api/mentorship-requests/ask-admin", headers=isha_headers, json=body).status_code == 204
    assert db_session.scalar(select(Notification).where(Notification.message == "Isha Verma asked for a mentor to be assigned."))
    assert api.get("/api/auth/me", headers=isha_headers).json()["profile"]["waiting_for_admin"] is True


def test_admin_assigns_a_mentor_to_a_waiting_mentee(api, db_session):
    headers = login_as(db_session, ADMIN)
    queue = api.get("/api/admin/escalations", headers=headers).json()
    assert [e["mentee"]["full_name"] for e in queue] == ["Neel Desai", "Dev Malhotra", "Ritika Sen"]  # oldest first

    neel_request = queue[0]
    assert neel_request["mentee"]["profile"]["waiting_for_admin"] is True
    response = api.post(f"/api/admin/escalations/{neel_request['id']}/assign", headers=headers,
                        json={"mentor_id": str(user(db_session, ISHAAN).id)})
    assert response.json()["status"] == "RESOLVED"
    assert response.json()["mentee"]["profile"]["waiting_for_admin"] is False  # not the value loaded before
    match = db_session.scalar(select(Mentorship).where(Mentorship.mentee_id == user(db_session, NEEL).id))
    assert match.status == MentorshipStatus.ACTIVE and match.assigned_by == user(db_session, ADMIN).id
    assert db_session.scalar(select(Notification).where(Notification.message == "An admin assigned Neel Desai to you."))

    full = api.post(f"/api/admin/escalations/{queue[1]['id']}/assign", headers=headers, json={"mentor_id": str(user(db_session, RAHUL).id)})
    assert full.json()["error"]["code"] == "MENTOR_AT_CAPACITY"


def test_admin_rejects_a_waiting_request(api, db_session):
    headers = login_as(db_session, ADMIN)
    dev_request = api.get("/api/admin/escalations", headers=headers).json()[1]
    response = api.post(f"/api/admin/escalations/{dev_request['id']}/reject", headers=headers,
                        json={"reason": "Other", "feedback": "Please update your needs first."})
    assert response.json()["status"] == "REJECTED"
    assert response.json()["mentee"]["profile"]["waiting_for_admin"] is False
    assert db_session.scalar(select(Notification).where(Notification.message == "An admin rejected your request: Please update your needs first."))
    again = api.post(f"/api/admin/escalations/{dev_request['id']}/reject", headers=headers, json={"reason": "Other", "feedback": "x"})
    assert again.json()["error"]["code"] == "ESCALATION_CLOSED"


# ---------- Notifications (S1-11) and overview (S1-12) ----------

def test_notifications_list_and_mark_read(api, db_session):
    headers = login_as(db_session, PRIYA)
    [item] = api.get("/api/notifications", headers=headers).json()
    assert item["text"] == 'Rahul Verma scheduled "Mock interview".' and item["read"] is False

    assert api.post("/api/notifications/read", headers=headers).status_code == 204
    assert api.get("/api/notifications", headers=headers).json()[0]["read"] is True


def test_admin_overview_numbers(api, db_session):
    assert api.get("/api/admin/overview", headers=login_as(db_session, ADMIN)).json() == {
        "mentors": 15, "mentees": 15, "verified_users": 21, "under_review": 7,
        "open_stalled": 3, "open_conflicts": 0, "active_mentorships": 5, "mentees_without_mentor": 4,
    }


# ---------- Sessions, feedback and meeting logs (S2-1 to S2-4) ----------

def session_id(db_session, topic: str) -> str:
    return str(db_session.scalar(select(MentorshipSession).where(MentorshipSession.topic == topic)).id)


def test_both_sides_list_their_sessions(api, db_session):
    priya = api.get("/api/sessions", headers=login_as(db_session, PRIYA)).json()
    assert [s["topic"] for s in priya] == ["Intro call", "Career chat", "DSA roadmap", "Mock interview", "Resume review"]
    assert [s["status"] for s in priya].count("SCHEDULED") == 2
    assert priya[0]["feedback"]["sentiment"] == "POSITIVE" and priya[0]["mentor_log"]["meeting_number"] == 1
    assert len(api.get("/api/sessions", headers=login_as(db_session, RAHUL)).json()) == 5


def test_scheduling_rules(api, db_session):
    priya_match = str(db_session.scalar(select(Mentorship).where(Mentorship.mentee_id == user(db_session, PRIYA).id)).id)
    body = {"mentorship_id": priya_match, "topic": "System design", "scheduled_at": "2099-01-01T10:00:00Z", "meeting_link": "https://meet.example.com/x"}

    created = api.post("/api/sessions", headers=login_as(db_session, RAHUL), json=body)
    assert created.status_code == 201 and created.json()["status"] == "SCHEDULED"
    assert created.json()["duration_mins"] == 60  # the default when none is given
    assert db_session.scalar(select(Notification).where(Notification.message == 'Rahul Verma scheduled "System design".'))

    past = api.post("/api/sessions", headers=login_as(db_session, RAHUL), json=body | {"scheduled_at": "2020-01-01T10:00:00Z"})
    assert past.json()["error"]["code"] == "SESSION_IN_PAST"
    assert api.post("/api/sessions", headers=login_as(db_session, MEERA), json=body).status_code == 404  # not her mentee
    naive = api.post("/api/sessions", headers=login_as(db_session, RAHUL), json=body | {"scheduled_at": "2099-01-01T10:00:00"})
    assert naive.status_code == 422  # a time without a time zone is ambiguous


def test_session_duration(api, db_session):
    priya_match = str(db_session.scalar(select(Mentorship).where(Mentorship.mentee_id == user(db_session, PRIYA).id)).id)
    body = {"mentorship_id": priya_match, "topic": "Mock interview", "scheduled_at": "2099-01-02T10:00:00Z", "meeting_link": "https://meet.example.com/y"}
    headers = login_as(db_session, RAHUL)

    created = api.post("/api/sessions", headers=headers, json=body | {"duration_mins": 45})
    assert created.status_code == 201 and created.json()["duration_mins"] == 45
    listed = {s["id"]: s for s in api.get("/api/sessions", headers=headers).json()}
    assert listed[created.json()["id"]]["duration_mins"] == 45

    for bad in (0, -30, 481, "an hour"):
        assert api.post("/api/sessions", headers=headers, json=body | {"duration_mins": bad}).status_code == 422


def test_mentee_feedback_rules(api, db_session):
    headers = login_as(db_session, PRIYA)
    body = {"sentiment": "NEUTRAL", "comment": "Good, but we ran out of time."}

    done = api.post(f"/api/sessions/{session_id(db_session, 'DSA roadmap')}/feedback", headers=headers, json=body)
    assert done.json()["feedback"]["comment"] == "Good, but we ran out of time."
    again = api.post(f"/api/sessions/{session_id(db_session, 'DSA roadmap')}/feedback", headers=headers, json=body)
    assert again.json()["error"]["code"] == "FEEDBACK_EXISTS"
    early = api.post(f"/api/sessions/{session_id(db_session, 'Mock interview')}/feedback", headers=headers, json=body)
    assert early.json()["error"]["code"] == "SESSION_NOT_COMPLETED"
    other = api.post(f"/api/sessions/{session_id(db_session, 'Career chat')}/feedback", headers=login_as(db_session, TANVI), json=body)
    assert other.status_code == 404


def test_mentor_log_completes_the_session(api, db_session):
    headers = login_as(db_session, RAHUL)
    body = {"meeting_number": 4, "category": "PROGRESS", "notes": "Covered trees and graphs."}

    logged = api.post(f"/api/sessions/{session_id(db_session, 'Mock interview')}/log", headers=headers, json=body)
    assert logged.json()["status"] == "COMPLETED" and logged.json()["mentor_log"]["meeting_number"] == 4
    assert db_session.scalar(select(Notification).where(Notification.message == 'Your mentor logged "Mock interview". Tell us how it went.'))
    again = api.post(f"/api/sessions/{session_id(db_session, 'Mock interview')}/log", headers=headers, json=body)
    assert again.json()["error"]["code"] == "LOG_EXISTS"


def test_admin_sees_feedback_from_both_sides(api, db_session):
    detail = api.get(f"/api/admin/users/{user(db_session, PRIYA).id}", headers=login_as(db_session, ADMIN)).json()

    entries = {(e["author_name"], e["context"], e["label"]) for e in detail["feedback"]}
    assert entries == {
        ("Priya Sharma", "Session feedback on Intro call", "Positive"),
        ("Rahul Verma", "Meeting log for Intro call", "Positive"),
        ("Priya Sharma", "Session feedback on Career chat", "Neutral"),
        ("Rahul Verma", "Meeting log for DSA roadmap", "Overall Progress Tracking"),
    }
    assert detail["feedback"][0]["context"] == "Meeting log for DSA roadmap"  # newest first


# ---------- Review fixes V-22 to V-28 ----------

@contextmanager
def query_count(db_session):
    queries = []

    def count(*_args):
        queries.append(1)

    event.listen(db_session.bind, "before_cursor_execute", count)
    try:
        yield queries
    finally:
        event.remove(db_session.bind, "before_cursor_execute", count)


def queries_for(api, db_session, url: str, headers: dict) -> int:
    db_session.expire_all()  # nothing cached from earlier requests
    with query_count(db_session) as queries:
        assert api.get(url, headers=headers).status_code == 200
    return len(queries)


def add_sessions(db_session, mentee_email: str, count: int) -> None:
    mentorship = db_session.scalar(
        select(Mentorship).where(Mentorship.mentee_id == user(db_session, mentee_email).id, Mentorship.status == MentorshipStatus.ACTIVE)
    )
    for n in range(count):
        item = MentorshipSession(mentorship=mentorship, topic=f"Extra {n}", scheduled_at=utcnow() - timedelta(days=n + 1),
                                 meeting_link="https://meet.example.com/x", status=SessionStatus.COMPLETED)
        item.feedback = SessionFeedback(sentiment=Sentiment.POSITIVE, comment="Fine.")
        item.log = SessionLog(meeting_number=10 + n, category=MentorLogCategory.PROGRESS, notes="Fine.")
        db_session.add(item)
    db_session.flush()


def test_v25_session_lists_cost_the_same_queries_for_any_number_of_sessions(api, db_session):
    url, headers = "/api/sessions", login_as(db_session, PRIYA)
    detail = f"/api/admin/users/{user(db_session, PRIYA).id}"
    before = queries_for(api, db_session, url, headers), queries_for(api, db_session, detail, login_as(db_session, ADMIN))
    add_sessions(db_session, PRIYA, 20)
    after = queries_for(api, db_session, url, headers), queries_for(api, db_session, detail, login_as(db_session, ADMIN))
    assert after == before


def test_v24_the_escalation_queue_costs_the_same_queries_at_any_length(api, db_session):
    headers = login_as(db_session, ADMIN)
    full = queries_for(api, db_session, "/api/admin/escalations", headers)
    assert len(api.get("/api/admin/escalations", headers=headers).json()) == 3
    for escalation in db_session.scalars(select(Escalation).where(Escalation.status == EscalationStatus.OPEN)).all()[1:]:
        escalation.status = EscalationStatus.RESOLVED
    db_session.flush()
    assert queries_for(api, db_session, "/api/admin/escalations", headers) == full


def test_v23_restricting_a_mentee_closes_their_waiting_admin_request(api, db_session):
    dev = user(db_session, DEV)
    api.post(f"/api/admin/users/{dev.id}/restrict", headers=login_as(db_session, ADMIN),
             json={"reason": "Other", "feedback": "Spam requests."})

    escalation = db_session.scalar(select(Escalation).where(Escalation.mentee_id == dev.id))
    assert escalation.status == EscalationStatus.REJECTED and escalation.resolved_by == user(db_session, ADMIN).id
    assert len(api.get("/api/admin/escalations", headers=login_as(db_session, ADMIN)).json()) == 2


def test_v26_no_feedback_on_a_session_logged_before_it_happens(api, db_session):
    mock = session_id(db_session, "Mock interview")  # two days from now
    api.post(f"/api/sessions/{mock}/log", headers=login_as(db_session, RAHUL),
             json={"meeting_number": 4, "category": "PROGRESS", "notes": "Prepared questions."})

    early = api.post(f"/api/sessions/{mock}/feedback", headers=login_as(db_session, PRIYA),
                     json={"sentiment": "POSITIVE", "comment": "Great."})
    assert early.status_code == 409 and early.json()["error"]["code"] == "SESSION_NOT_STARTED"


def schedule(api, db_session, topic: str):
    priya_match = str(db_session.scalar(select(Mentorship).where(Mentorship.mentee_id == user(db_session, PRIYA).id)).id)
    return api.post("/api/sessions", headers=login_as(db_session, RAHUL), json={
        "mentorship_id": priya_match, "topic": topic, "scheduled_at": "2099-01-01T10:00:00Z", "meeting_link": "https://meet.example.com/x",
    })


def test_v27_no_sessions_with_a_restricted_mentee(api, db_session):
    priya = user(db_session, PRIYA)
    priya.status = AccountStatus.RESTRICTED
    db_session.flush()

    assert schedule(api, db_session, "System design").json()["error"]["code"] == "MENTEE_UNAVAILABLE"


def test_v28_upcoming_sessions_are_capped(api, db_session, monkeypatch):
    monkeypatch.setattr(sessions_service, "MAX_UPCOMING_SESSIONS", 3)  # the demo already has 2 upcoming

    assert schedule(api, db_session, "One more").status_code == 201
    capped = schedule(api, db_session, "Too many")
    assert capped.status_code == 409 and capped.json()["error"]["code"] == "TOO_MANY_SESSIONS"
