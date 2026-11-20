"""Making admins: the first one on startup, others with scripts/create_admin.py."""

import pytest

from app.core.security import verify_password
from app.models.enums import AccountStatus, UserRole
from app.services.users import create_admin, ensure_admin


def test_creates_a_verified_admin_who_can_log_in(db_session):
    user = create_admin(db_session, " Admin@Study.IITM.ac.in ", " Programme Office ", "admin-password")
    assert (user.email, user.full_name) == ("admin@study.iitm.ac.in", "Programme Office")
    assert (user.role, user.status) == (UserRole.ADMIN, AccountStatus.VERIFIED)
    assert verify_password("admin-password", user.password_hash)


@pytest.mark.parametrize(
    ("email", "name", "password"),
    [("not-an-email", "Admin", "admin-password"), ("a@study.iitm.ac.in", " ", "admin-password"), ("a@study.iitm.ac.in", "Admin", "short")],
)
def test_rejects_bad_input(db_session, email, name, password):
    with pytest.raises(ValueError):
        create_admin(db_session, email, name, password)


def test_refuses_an_email_already_in_use(db_session):
    create_admin(db_session, "admin@study.iitm.ac.in", "Admin", "admin-password")
    with pytest.raises(ValueError, match="already exists"):
        create_admin(db_session, "ADMIN@study.iitm.ac.in", "Admin Two", "admin-password")


def test_startup_creates_the_first_admin_once(db_session):
    first = ensure_admin(db_session, "admin@example.com", "admin-password")
    assert (first.role, first.full_name) == (UserRole.ADMIN, "Admin")
    # A later start with a different password changes nothing.
    assert ensure_admin(db_session, "admin@example.com", "another-password") is None
    assert verify_password("admin-password", first.password_hash)
