"""Sprint 2 end to end, on the demo data: ending a mentorship (S2-5), the scheduled jobs (S2-6), admin conflicts
(S2-7), extra capacity (S2-8), chat (S2-9), admin analytics (S2-10) and compliance reports (S2-11).

Needs PostgreSQL: tests/conftest.py starts the bundled one unless TEST_DATABASE_URL is set.
"""

import csv
import io
from contextlib import nullcontext
from datetime import date, datetime, timedelta

from sqlalchemy import select

from app.api.routes import admin as admin_routes
from app.models import AdminAction, ComplianceReport, EndRequest, Escalation, Mentorship, MentorshipSession, Notification, OtpCode, RevokedToken, User
from app.models.common import utcnow
from app.models.enums import (
    AccountStatus, AdminActionType, EndRequestStatus, EscalationStatus, MentorshipStatus, OtpPurpose, ReportStatus, SessionStatus,
    UserRole,
)
from app.services import end_requests, jobs
from app.services.analytics import INDIA
from app.services.matching import active_counts
from app.services.storage import LocalStorage
from tests.test_matching_db import ADMIN, DEV, PRIYA, RAHUL, TANVI, api, demo, login_as, user  # noqa: F401  (fixtures)


def priya_and_rahul(db_session) -> Mentorship:
    return db_session.scalar(select(Mentorship).where(
        Mentorship.mentee_id == user(db_session, PRIYA).id, Mentorship.status == MentorshipStatus.ACTIVE,
    ))


def ask_to_end(api, db_session, who: str, reason: str = "SCOPE_MISMATCH"):
    body = {"mentorship_id": str(priya_and_rahul(db_session).id), "reason": reason, "exit_feedback": "It isn't working out."}
    return api.post("/api/end-requests", json=body, headers=login_as(db_session, who))


def notices(db_session, email: str) -> list[str]:
    return list(db_session.scalars(select(Notification.message).where(Notification.user_id == user(db_session, email).id)))


# ---------- Ending a mentorship (S2-5) ----------

def test_mentee_asks_to_end_and_the_mentor_confirms(api, db_session):
    mentorship = priya_and_rahul(db_session)
    ahead = MentorshipSession(
        mentorship=mentorship, topic="Next week", scheduled_at=utcnow() + timedelta(days=7),
        meeting_link="https://meet.google.com/abc-defg-hij", status=SessionStatus.SCHEDULED,
    )
    db_session.add(ahead)
    db_session.flush()
    created = ask_to_end(api, db_session, PRIYA)
    assert created.status_code == 201
    request = created.json()
    assert request["status"] == "PENDING" and request["confirm_deadline"] is not None  # mentee: 5-day clock (R-10)
    assert "Priya Sharma asked to end your mentorship. Please respond within 5 days." in notices(db_session, RAHUL)
    assert ask_to_end(api, db_session, RAHUL).json()["error"]["code"] == "END_REQUEST_EXISTS"  # R-15

    # Only the other side answers, and only the person who asked withdraws.
    own = api.post(f"/api/end-requests/{request['id']}/confirm", json={"feedback": "Ok"}, headers=login_as(db_session, PRIYA))
    assert own.status_code == 403
    theirs = api.post(f"/api/end-requests/{request['id']}/withdraw", headers=login_as(db_session, RAHUL))
    assert theirs.status_code == 403

    done = api.post(f"/api/end-requests/{request['id']}/confirm", json={"feedback": "Agreed, good luck."}, headers=login_as(db_session, RAHUL))
    assert done.json()["status"] == "CONFIRMED" and done.json()["response_feedback"] == "Agreed, good luck."
    db_session.refresh(mentorship)
    assert mentorship.status == MentorshipStatus.ENDED and mentorship.ended_at is not None
    db_session.refresh(ahead)
    assert ahead.status == SessionStatus.CANCELLED  # no longer "Upcoming" for either side
    assert "Rahul Verma confirmed the end of your mentorship." in notices(db_session, PRIYA)
    again = api.post(f"/api/end-requests/{request['id']}/dispute", json={"feedback": "No"}, headers=login_as(db_session, RAHUL))
    assert again.json()["error"]["code"] == "END_REQUEST_CLOSED"


def test_a_mentors_request_has_no_deadline_and_can_be_withdrawn(api, db_session):
    request = ask_to_end(api, db_session, RAHUL, "MENTOR_UNAVAILABLE").json()
    assert request["confirm_deadline"] is None
    assert "Rahul Verma wants to end your mentorship. Please confirm." in notices(db_session, PRIYA)

    withdrawn = api.post(f"/api/end-requests/{request['id']}/withdraw", headers=login_as(db_session, RAHUL))
    assert withdrawn.json()["status"] == "WITHDRAWN"
    assert priya_and_rahul(db_session) is not None  # still active


def test_only_the_pair_can_see_or_end_their_mentorship(api, db_session):
    assert ask_to_end(api, db_session, TANVI).status_code == 404
    request = ask_to_end(api, db_session, PRIYA).json()
    assert api.get(f"/api/end-requests/{request['id']}", headers=login_as(db_session, TANVI)).status_code == 404
    assert [r["id"] for r in api.get("/api/end-requests", headers=login_as(db_session, RAHUL)).json()] == [request["id"]]
    assert api.get("/api/end-requests", headers=login_as(db_session, TANVI)).json() == []


# ---------- Disputes and admin conflicts (S2-5, S2-7) ----------

def dispute(api, db_session):
    request = ask_to_end(api, db_session, RAHUL, "GOALS_COMPLETED").json()
    response = api.post(f"/api/end-requests/{request['id']}/dispute", json={"feedback": "I still need help."}, headers=login_as(db_session, PRIYA))
    assert response.json()["status"] == "DISPUTED"
    return request


def conflicts(api, db_session) -> list[dict]:
    queue = api.get("/api/admin/escalations", headers=login_as(db_session, ADMIN)).json()
    return [e for e in queue if e["type"] == "CONFLICT"]


def test_a_dispute_goes_to_the_admins_and_resolving_ends_the_mentorship(api, db_session):
    mentorship = priya_and_rahul(db_session)
    request = dispute(api, db_session)
    [conflict] = conflicts(api, db_session)
    assert conflict["mentor_name"] == "Rahul Verma" and conflict["wants"] == "Completion"
    assert conflict["reason"] == "Goals Successfully Completed" and conflict["message"] == "I still need help."
    assert conflict["end_request_id"] == request["id"] and conflict["author_name"] == "Priya Sharma"
    # No second request while the admins decide.
    assert ask_to_end(api, db_session, PRIYA).json()["error"]["code"] == "CONFLICT_OPEN"

    resolved = api.post(f"/api/admin/escalations/{conflict['id']}/resolve", headers=login_as(db_session, ADMIN))
    assert resolved.json()["status"] == "RESOLVED"
    db_session.refresh(mentorship)
    assert mentorship.status == MentorshipStatus.ENDED
    assert db_session.get(EndRequest, request["id"]).status == EndRequestStatus.CONFIRMED
    assert "An admin closed your mentorship. You can look for a new mentor." in notices(db_session, PRIYA)
    assert "An admin closed one of your mentorships." in notices(db_session, RAHUL)
    action = db_session.scalar(select(AdminAction).where(AdminAction.escalation_id == conflict["id"]))
    assert action.action == AdminActionType.RESOLVE_CONFLICT

    # The admin's feedback view shows both sides of the end request.
    detail = api.get(f"/api/admin/users/{user(db_session, PRIYA).id}", headers=login_as(db_session, ADMIN)).json()
    entries = {(e["author_name"], e["context"], e["label"]) for e in detail["feedback"]}
    assert ("Rahul Verma", "Request to end mentorship", "Goals Successfully Completed") in entries
    assert ("Priya Sharma", "Response to end request", "Disputed") in entries


def test_rejecting_a_conflict_keeps_the_mentorship(api, db_session):
    request = dispute(api, db_session)
    [conflict] = conflicts(api, db_session)
    body = {"reason": "Other", "feedback": "Please keep working together for now."}
    assert api.post(f"/api/admin/escalations/{conflict['id']}/reject", json=body, headers=login_as(db_session, ADMIN)).status_code == 200
    assert db_session.get(EndRequest, request["id"]).status == EndRequestStatus.WITHDRAWN
    assert priya_and_rahul(db_session) is not None
    assert ask_to_end(api, db_session, PRIYA).status_code == 201  # they can ask again later


def test_only_conflicts_can_be_resolved(api, db_session):
    stalled = db_session.scalar(select(Escalation).where(Escalation.mentee_id == user(db_session, DEV).id))
    response = api.post(f"/api/admin/escalations/{stalled.id}/resolve", headers=login_as(db_session, ADMIN))
    assert response.json()["error"]["code"] == "NOT_CONFLICT"


# ---------- Scheduled jobs (S2-6) ----------

def test_an_unanswered_mentee_request_is_escalated_after_its_deadline(api, db_session):
    request = ask_to_end(api, db_session, PRIYA).json()
    assert end_requests.escalate_expired(db_session) == 0  # not yet

    assert end_requests.escalate_expired(db_session, utcnow() + timedelta(days=5, minutes=1)) == 1
    assert db_session.get(EndRequest, request["id"]).status == EndRequestStatus.AUTO_ESCALATED
    [conflict] = conflicts(api, db_session)
    assert conflict["author_name"] == "Priya Sharma" and conflict["message"] == "It isn't working out."


def test_session_reminders_go_out_a_day_ahead_once(db_session, demo):
    mentorship = priya_and_rahul(db_session)
    now = utcnow()
    for hours, topic in ((23.5, "Mock interview"), (10, "Resume review"), (30, "System design")):
        db_session.add(MentorshipSession(
            mentorship=mentorship, topic=topic, scheduled_at=now + timedelta(hours=hours),
            meeting_link="https://meet.google.com/abc-defg-hij", status=SessionStatus.SCHEDULED,
        ))
    db_session.flush()

    assert jobs.send_session_reminders(db_session, now) == 1
    assert 'Reminder: "Mock interview" with Rahul Verma is tomorrow.' in notices(db_session, PRIYA)
    assert 'Reminder: "Mock interview" with Priya Sharma is tomorrow.' in notices(db_session, RAHUL)
    assert jobs.send_session_reminders(db_session, now + timedelta(hours=1)) == 0  # the next run's slice


def test_old_email_codes_are_deleted(db_session, demo):
    owner = user(db_session, TANVI)
    now = utcnow()
    for expired in (now - timedelta(days=2), now - timedelta(hours=1)):
        db_session.add(OtpCode(user_id=owner.id, code_hash="x", purpose=OtpPurpose.REGISTRATION, expires_at=expired))
    db_session.flush()

    db_session.add_all([RevokedToken(jti="a" * 32, expires_at=now - timedelta(hours=1)), RevokedToken(jti="b" * 32, expires_at=now + timedelta(hours=1))])
    db_session.flush()

    assert jobs.delete_old_codes(db_session, now) == 1
    assert len(db_session.scalars(select(OtpCode).where(OtpCode.user_id == owner.id)).all()) == 1
    assert [token.jti for token in db_session.scalars(select(RevokedToken))] == ["b" * 32]  # only the unexpired one is kept


# ---------- Extra capacity (S2-8) ----------

def leave_only_full_mentors(db_session):
    mentors = db_session.scalars(select(User).where(User.role == UserRole.MENTOR, User.status == AccountStatus.VERIFIED)).all()
    counts = active_counts(db_session, [m.id for m in mentors])
    for mentor in mentors:
        if counts.get(mentor.id, 0) < mentor.mentor_profile.capacity:
            mentor.status = AccountStatus.RESTRICTED
    db_session.flush()


def test_capacity_prompt_only_when_every_mentor_is_full(api, db_session):
    rahul = user(db_session, RAHUL)
    admin = login_as(db_session, ADMIN)
    response = api.post("/api/admin/capacity-requests", json={"mentor_id": str(rahul.id)}, headers=admin)
    assert response.json()["error"]["code"] == "MENTORS_AVAILABLE"

    leave_only_full_mentors(db_session)
    assert api.post("/api/admin/capacity-requests", json={"mentor_id": str(rahul.id)}, headers=admin).status_code == 201
    again = api.post("/api/admin/capacity-requests", json={"mentor_id": str(rahul.id)}, headers=admin)
    assert again.json()["error"]["code"] == "CAPACITY_REQUEST_EXISTS"
    me = api.get("/api/auth/me", headers=login_as(db_session, RAHUL)).json()
    assert me["profile"]["capacity_prompt"] is True


def test_mentor_opts_in_or_declines(api, db_session):
    leave_only_full_mentors(db_session)
    rahul = user(db_session, RAHUL)
    admin = login_as(db_session, ADMIN)
    api.post("/api/admin/capacity-requests", json={"mentor_id": str(rahul.id)}, headers=admin)

    accepted = api.post("/api/me/capacity-request/accept", headers=login_as(db_session, RAHUL)).json()
    assert accepted["profile"]["capacity"] == 2 and accepted["profile"]["capacity_prompt"] is False
    assert "Rahul Verma opted in to take one more mentee." in notices(db_session, ADMIN)
    gone = api.post("/api/me/capacity-request/decline", headers=login_as(db_session, RAHUL))
    assert gone.json()["error"]["code"] == "NO_CAPACITY_REQUEST"


def test_a_mentor_with_room_isnt_prompted(api, db_session):
    meera = user(db_session, "meera.j@alumni.iitm.ac.in")
    response = api.post("/api/admin/capacity-requests", json={"mentor_id": str(meera.id)}, headers=login_as(db_session, ADMIN))
    assert response.json()["error"]["code"] == "MENTOR_HAS_ROOM"


# ---------- Chat (S2-9) ----------

def test_chat_between_a_matched_pair(api, db_session):
    mentorship_id = priya_and_rahul(db_session).id
    priya, rahul = login_as(db_session, PRIYA), login_as(db_session, RAHUL)

    sent = api.post(f"/api/chats/{mentorship_id}/messages", json={"text": "  Hi Rahul!  "}, headers=priya)
    assert sent.status_code == 201 and sent.json()["text"] == "Hi Rahul!" and sent.json()["read"] is False
    [conversation] = api.get("/api/chats", headers=rahul).json()
    assert conversation["partner_name"] == "Priya Sharma" and conversation["unread"] == 1
    assert conversation["last_message"]["text"] == "Hi Rahul!"

    # Polling with `after` returns only newer messages.
    after = sent.json()["created_at"]
    reply = api.post(f"/api/chats/{mentorship_id}/messages", json={"text": "Hello!"}, headers=rahul).json()
    newer = api.get(f"/api/chats/{mentorship_id}/messages", params={"after": after}, headers=priya).json()
    assert [m["id"] for m in newer] == [reply["id"]]

    assert api.post(f"/api/chats/{mentorship_id}/read", headers=rahul).status_code == 204
    assert api.get("/api/chats", headers=rahul).json()[0]["unread"] == 0
    thread = api.get(f"/api/chats/{mentorship_id}/messages", headers=priya).json()
    assert [(m["text"], m["read"]) for m in thread] == [("Hi Rahul!", True), ("Hello!", False)]


def test_chat_is_private_and_read_only_after_the_mentorship_ends(api, db_session):
    mentorship = priya_and_rahul(db_session)
    priya = login_as(db_session, PRIYA)
    api.post(f"/api/chats/{mentorship.id}/messages", json={"text": "Thanks for everything."}, headers=priya)
    assert api.get(f"/api/chats/{mentorship.id}/messages", headers=login_as(db_session, TANVI)).status_code == 404

    mentorship.status = MentorshipStatus.ENDED
    db_session.flush()
    closed = api.post(f"/api/chats/{mentorship.id}/messages", json={"text": "One more thing"}, headers=priya)
    assert closed.json()["error"]["code"] == "CHAT_CLOSED"
    [conversation] = api.get("/api/chats", headers=priya).json()
    assert conversation["status"] == "ENDED"  # earlier messages stay readable (R-12)
    assert len(api.get(f"/api/chats/{mentorship.id}/messages", headers=priya).json()) == 1


# ---------- Admin analytics (S2-10) ----------

def test_analytics_counts_match_the_data(api, db_session):
    charts = api.get("/api/admin/analytics", params={"weeks": 8}, headers=login_as(db_session, ADMIN)).json()
    starts = [date.fromisoformat(d) for d in charts["week_starts"]]
    assert len(starts) == 8 and all(d.weekday() == 0 for d in starts)

    def bucket(moments) -> list[int]:
        counts = [0] * 8
        for moment in moments:
            index = (moment.astimezone(INDIA).date() - starts[0]).days // 7
            if 0 <= index < 8:
                counts[index] += 1
        return counts

    people = db_session.scalars(select(User).where(User.role != UserRole.ADMIN, User.status != AccountStatus.PENDING_OTP)).all()
    assert charts["signups"] == bucket(u.created_at for u in people)
    sessions = db_session.scalars(select(MentorshipSession).where(MentorshipSession.status != SessionStatus.CANCELLED)).all()
    assert charts["sessions"] == bucket(s.scheduled_at for s in sessions)
    assert sum(charts["signups"]) > 0 and sum(charts["sessions"]) > 0
    assert charts["mentee_status"] == {"matched": 5, "looking_for_mentor": 4, "under_review": 4, "rejected_or_restricted": 2}


def test_analytics_is_for_admins_only(api, db_session):
    assert api.get("/api/admin/analytics", headers=login_as(db_session, PRIYA)).status_code == 403
    assert api.get("/api/admin/analytics", params={"weeks": 0}, headers=login_as(db_session, ADMIN)).status_code == 422


def test_overview_counts_open_conflicts(api, db_session):
    dispute(api, db_session)
    overview = api.get("/api/admin/overview", headers=login_as(db_session, ADMIN)).json()
    assert overview["open_conflicts"] == 1
    assert db_session.scalar(select(Escalation).where(Escalation.status == EscalationStatus.OPEN, Escalation.type == "CONFLICT"))


# ---------- Compliance reports (S2-11) ----------

def build_reports_here(monkeypatch, db_session):
    """The route builds reports in a background task with its own session; point it at the test session."""
    monkeypatch.setattr(admin_routes, "SessionLocal", lambda: nullcontext(db_session))


def test_admin_requests_a_report_and_downloads_the_csv(api, db_session, monkeypatch):
    build_reports_here(monkeypatch, db_session)
    admin = login_as(db_session, ADMIN)
    today = utcnow().astimezone(INDIA).date()
    body = {"period_start": (today - timedelta(days=60)).isoformat(), "period_end": today.isoformat()}

    queued = api.post("/api/admin/reports", json=body, headers=admin)
    assert queued.status_code == 202 and queued.json()["status"] == "QUEUED"
    [report] = api.get("/api/admin/reports", headers=admin).json()
    assert report["status"] == "DONE" and report["scheduled"] is False
    assert any(n.startswith("Your compliance report for") for n in notices(db_session, ADMIN))

    download = api.get(f"/api/admin/reports/{report['id']}/file", headers=admin)
    assert download.status_code == 200 and download.headers["content-type"].startswith("text/csv")
    rows = list(csv.reader(io.StringIO(download.content.decode("utf-8-sig"))))
    assert rows[0][0].startswith("Compliance report,") and rows[1][0] == "Mentee"
    by_mentee = {row[0]: dict(zip(rows[1], row)) for row in rows[2:]}
    priya = by_mentee["Priya Sharma"]
    assert priya["Mentor"] == "Rahul Verma" and priya["Status"] == "ACTIVE"
    assert int(priya["Sessions completed"]) >= 1 and priya["Health"] in {"On track", "Needs attention"}
    assert len(by_mentee) == 5  # the five active demo mentorships


def test_report_rules(api, db_session):
    admin = login_as(db_session, ADMIN)
    backwards = api.post("/api/admin/reports", json={"period_start": "2026-11-10", "period_end": "2026-11-01"}, headers=admin)
    assert backwards.json()["error"]["code"] == "INVALID_PERIOD"
    too_long = api.post("/api/admin/reports", json={"period_start": "2024-01-01", "period_end": "2026-01-01"}, headers=admin)
    assert too_long.json()["error"]["code"] == "INVALID_PERIOD"
    assert api.get("/api/admin/reports", headers=login_as(db_session, PRIYA)).status_code == 403

    waiting = ComplianceReport(period_start=date(2026, 11, 1), period_end=date(2026, 11, 2))
    db_session.add(waiting)
    db_session.flush()
    assert api.get(f"/api/admin/reports/{waiting.id}/file", headers=admin).json()["error"]["code"] == "REPORT_NOT_READY"


def test_monthly_job_reports_on_the_previous_month(db_session, demo, tmp_path):
    report = jobs.monthly_compliance_report(db_session, LocalStorage(tmp_path), now=datetime(2026, 12, 1, 4, 0, tzinfo=INDIA))
    assert (report.period_start, report.period_end) == (date(2026, 11, 1), date(2026, 11, 30))
    assert report.status == ReportStatus.DONE and report.requested_by is None
    assert (tmp_path / report.file_url).is_file()


def test_report_text_cant_run_as_a_spreadsheet_formula():
    from app.services.reports import _safe

    assert _safe("=HYPERLINK(\"http://x\")") == "'=HYPERLINK(\"http://x\")"
    assert _safe("@SUM(A1)") == "'@SUM(A1)" and _safe("Priya Sharma") == "Priya Sharma"
