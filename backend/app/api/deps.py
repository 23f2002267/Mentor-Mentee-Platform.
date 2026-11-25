"""Who is calling: login checks shared by every protected endpoint.

- `CurrentUser`: any logged-in account that has verified its email and isn't restricted. UNDER_REVIEW and
  REJECTED accounts get through, so they can see their read-only screen and edit their profile (R-07).
- `VerifiedUser`: additionally requires an approved (VERIFIED) account, for matching, sessions and chat.
- `require_role(...)`: limits an endpoint to mentees, mentors or admins.
"""

import uuid
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.tokens import TokenError, decode_access_token, password_fingerprint
from app.db.session import get_db
from app.models import RevokedToken, User
from app.models.enums import AccountStatus, UserRole
from app.services.accounts import restricted_error
from app.services.storage import LocalStorage, get_storage

bearer = HTTPBearer(auto_error=False, description="The access_token from login")

Db = Annotated[Session, Depends(get_db)]
Storage = Annotated[LocalStorage, Depends(get_storage)]


def get_current_user(
    db: Db, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]
) -> User:
    if credentials is None:
        raise AppError(401, "NOT_AUTHENTICATED", "Log in to continue.")
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = uuid.UUID(str(payload.get("sub")))
    except TokenError as exc:
        raise AppError(401, exc.code, exc.message) from exc
    except ValueError as exc:
        raise AppError(401, "INVALID_TOKEN", "Your login token is not valid. Please log in again.") from exc
    user = db.get(User, user_id)
    # A changed password changes the fingerprint, which logs out every older token.
    if user is None or password_fingerprint(user.password_hash) != payload.get("pwd"):
        raise AppError(401, "INVALID_TOKEN", "Your login is no longer valid. Please log in again.")
    if payload.get("jti") and db.get(RevokedToken, payload["jti"]):  # logged out (older tokens have no jti)
        raise AppError(401, "INVALID_TOKEN", "You have logged out. Please log in again.")
    if user.status == AccountStatus.RESTRICTED:
        raise restricted_error(db, user)
    if user.status == AccountStatus.PENDING_OTP:
        raise AppError(403, "EMAIL_NOT_VERIFIED", "Finish verifying your email first.")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_verified_user(user: CurrentUser) -> User:
    if user.status != AccountStatus.VERIFIED:
        raise AppError(403, "ACCOUNT_NOT_VERIFIED", "This is available once an admin approves your account.")
    return user


VerifiedUser = Annotated[User, Depends(get_verified_user)]


def require_role(*roles: UserRole, verified: bool = False):
    """Limits an endpoint to these roles. With `verified=True` the account must also be approved."""

    def check(user: Annotated[User, Depends(get_verified_user if verified else get_current_user)]) -> User:
        if user.role not in roles:
            raise AppError(403, "FORBIDDEN", "Your account can't do this.")
        return user

    return check


AdminUser = Annotated[User, Depends(require_role(UserRole.ADMIN))]
VerifiedMentee = Annotated[User, Depends(require_role(UserRole.MENTEE, verified=True))]
VerifiedMentor = Annotated[User, Depends(require_role(UserRole.MENTOR, verified=True))]
MenteeOrMentor = Annotated[User, Depends(require_role(UserRole.MENTEE, UserRole.MENTOR, verified=True))]
MenteeOrAdmin = Annotated[User, Depends(require_role(UserRole.MENTEE, UserRole.ADMIN, verified=True))]
