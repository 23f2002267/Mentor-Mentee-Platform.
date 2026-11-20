"""Match percentages, admin decision rules and access checks, without a database."""

import pytest

from app.core.errors import AppError
from app.models import User
from app.models.enums import AccountStatus, AdminActionType, RejectionReason, UserRole
from app.services.admin_accounts import check_decision, reason_from
from app.services.matching import match_percent

PRIYA_NEEDS, PRIYA_INTERESTS = ["Tech / AI", "Interview Prep"], ["Software", "Programming"]


@pytest.mark.parametrize(
    ("domains", "tags", "expected"),
    [
        # Rahul: both needs and both interests match.
        (["Tech / AI", "Higher Studies / Masters", "Interview Prep"], ["Data science", "Software", "Programming"], 98),
        # Kavya: one need (2 of 6 points).
        (["Product", "Interview Prep"], ["Product", "Communication", "Interviews"], 66),
        # Anil: nothing in common.
        (["Higher Studies / Masters", "Deep Learning"], ["PhD", "Masters"], 50),
        # Pooja: both needs, one interest (5 of 6 points).
        (["System Design", "Interview Prep", "Tech / AI"], ["Software", "Communication", "Interviews"], 90),
    ],
)
def test_match_percent_follows_the_frontend_formula(domains, tags, expected):
    assert match_percent(PRIYA_NEEDS, PRIYA_INTERESTS, domains, tags) == expected


def test_match_percent_without_needs_or_interests_is_50():
    assert match_percent([], [], ["Tech / AI"], ["Software"]) == 50


def test_filter_chips_replace_the_mentee_interests():
    # Wanting only "Masters": a mentor tagged Masters earns that point; Software no longer counts.
    assert match_percent(["Deep Learning"], ["Masters"], ["Deep Learning"], ["Masters"]) == 98
    assert match_percent(["Deep Learning"], ["Masters"], ["Deep Learning"], ["Software"]) == 82


@pytest.mark.parametrize(
    ("status", "action", "allowed"),
    [
        (AccountStatus.UNDER_REVIEW, AdminActionType.APPROVE, True),
        (AccountStatus.UNDER_REVIEW, AdminActionType.REJECT, True),
        (AccountStatus.VERIFIED, AdminActionType.APPROVE, False),
        (AccountStatus.REJECTED, AdminActionType.APPROVE, False),
        (AccountStatus.VERIFIED, AdminActionType.RESTRICT, True),
        (AccountStatus.UNDER_REVIEW, AdminActionType.RESTRICT, False),
        (AccountStatus.RESTRICTED, AdminActionType.LIFT_RESTRICTION, True),
        (AccountStatus.VERIFIED, AdminActionType.LIFT_RESTRICTION, False),
    ],
)
def test_decisions_only_from_the_right_status(status, action, allowed):
    user = User(role=UserRole.MENTEE, status=status)
    if allowed:
        check_decision(user, action)
    else:
        with pytest.raises(AppError) as error:
            check_decision(user, action)
        assert error.value.code == "INVALID_STATUS"


def test_admin_accounts_cant_be_changed():
    with pytest.raises(AppError) as error:
        check_decision(User(role=UserRole.ADMIN, status=AccountStatus.VERIFIED), AdminActionType.RESTRICT)
    assert error.value.code == "CANNOT_CHANGE_ADMIN"


def test_reasons_accept_the_frontend_labels_and_the_enum_names():
    assert reason_from("Invalid proof") == RejectionReason.INVALID_PROOF
    assert reason_from("Incomplete details") == RejectionReason.INCOMPLETE_DETAILS
    assert reason_from("OTHER") == RejectionReason.OTHER
    with pytest.raises(AppError):
        reason_from("Because")


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("get", "/api/mentors"),
        ("get", "/api/mentorship-requests"),
        ("post", "/api/mentorship-requests/00000000-0000-0000-0000-000000000000/accept"),
        ("get", "/api/admin/users?role=MENTOR"),
        ("post", "/api/admin/users/00000000-0000-0000-0000-000000000000/approve"),
    ],
)
def test_matching_and_admin_endpoints_need_a_login(client, method, path):
    response = getattr(client, method)(path)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "NOT_AUTHENTICATED"


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("get", "/api/me/mentorships"),
        ("post", "/api/mentorship-requests/ask-admin"),
        ("get", "/api/notifications"),
        ("post", "/api/notifications/read"),
        ("get", "/api/admin/overview"),
        ("get", "/api/admin/escalations"),
        ("post", "/api/admin/escalations/00000000-0000-0000-0000-000000000000/assign"),
    ],
)
def test_sprint_1_endpoints_need_a_login(client, method, path):
    assert getattr(client, method)(path).status_code == 401


@pytest.mark.parametrize(
    ("method", "path"),
    [("get", "/api/sessions"), ("post", "/api/sessions"), ("post", "/api/sessions/00000000-0000-0000-0000-000000000000/log")],
)
def test_session_endpoints_need_a_login(client, method, path):
    assert getattr(client, method)(path).status_code == 401
