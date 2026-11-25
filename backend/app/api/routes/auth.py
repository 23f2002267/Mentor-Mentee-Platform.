"""Registration, email codes, login and passwords (S1-3)."""

from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Request, Response, UploadFile
from fastapi.security import HTTPAuthorizationCredentials

from app.api.deps import CurrentUser, Db, Storage, bearer
from app.api.openapi import errors
from app.core.config import get_settings
from app.core.errors import AppError
from app.core.rate_limit import limit
from app.core.tokens import TokenError, create_access_token, decode_access_token
from app.models import RevokedToken, User
from app.models.enums import AcademicLevel, PrimaryCategory
from app.schemas.auth import (
    ChangePasswordIn,
    CodeSentOut,
    EmailIn,
    LoginIn,
    MentorRegistrationIn,
    TokenOut,
    VerifyCodeIn,
)
from app.schemas.users import UserOut
from app.services import accounts
from app.services.email import otp_email, send_email, temporary_password_email
from app.services.storage import MAX_DOCUMENT_BYTES
from app.services.users import build_user_out, first_name

router = APIRouter(prefix="/auth", tags=["Auth"])


def _code_sent(background: BackgroundTasks, sent: accounts.CodeSent) -> CodeSentOut:
    settings = get_settings()
    if sent.code is not None:  # no code means the one emailed moments ago is still in use
        background.add_task(
            send_email, otp_email(sent.user.email, first_name(sent.user.full_name), sent.code, settings.otp_valid_minutes)
        )
    return CodeSentOut(
        email=sent.user.email,
        status=sent.user.status,
        code_expires_at=sent.otp.expires_at,
        resend_available_at=sent.otp.created_at + timedelta(seconds=settings.otp_resend_seconds),
    )


def _token(db: Db, user: User, request: Request, remember_me: bool = False) -> TokenOut:
    settings = get_settings()
    lifetime = timedelta(days=settings.remember_me_days) if remember_me else timedelta(hours=settings.access_token_hours)
    token, expires_at = create_access_token(user.id, user.password_hash, lifetime)
    return TokenOut(access_token=token, expires_at=expires_at, user=build_user_out(db, user, request))


@router.post("/register/mentee", status_code=201, response_model=CodeSentOut, summary="Register as a mentee", dependencies=[limit("register-mentee", 20, 600)], openapi_extra=errors(EMAIL_TAKEN=409, ROLL_NUMBER_TAKEN=409, NAME_REQUIRED=422, ROLL_NUMBER_REQUIRED=422, INVALID_EMAIL=422, INVALID_CATEGORY=422, SECONDARY_REQUIRED=422, DESCRIPTION_REQUIRED=422, INVALID_FILE=422, INVALID_FILE_TYPE=422, FILE_TOO_LARGE=422, OTP_RESEND_TOO_SOON=429))
def register_mentee(
    background: BackgroundTasks,
    db: Db,
    storage: Storage,
    email: Annotated[str, Form(max_length=254, description="An @ds.study.iitm.ac.in address")],
    full_name: Annotated[str, Form(min_length=1, max_length=120)],
    roll_number: Annotated[str, Form(min_length=1, max_length=20)],
    password: Annotated[str, Form(min_length=8, max_length=128)],
    academic_level: Annotated[AcademicLevel, Form()],
    primary: Annotated[PrimaryCategory, Form(description="Primary guidance category")],
    document: Annotated[UploadFile, File(description="Student ID card: PDF, JPG or PNG, at most 5 MB")],
    secondary: Annotated[str | None, Form(max_length=80, description="Required unless primary is OTHER")] = None,
    other_description: Annotated[str | None, Form(max_length=500, description="Required when the need is Other")] = None,
) -> CodeSentOut:
    """Step 1 of mentee sign-up: saves the details as a PENDING_OTP account and emails a 6-digit code.

    Sent as multipart form data, because it includes the student ID file. Signing up again with the same
    email before verifying replaces the earlier attempt; within 30 seconds of the last code, that code stays
    valid and no new email is sent. Limited to 20 sign-ups per address per 10 minutes.
    """
    if not full_name.strip():
        raise AppError(422, "NAME_REQUIRED", "Enter your full name.")
    sent = accounts.register_mentee(
        db,
        storage,
        email=email.strip().lower(),
        full_name=full_name.strip(),
        roll_number=roll_number,
        password=password,
        academic_level=academic_level,
        primary=primary,
        secondary=secondary,
        other_description=other_description,
        document=document.file.read(MAX_DOCUMENT_BYTES + 1),
        document_name=document.filename,
    )
    return _code_sent(background, sent)


@router.post("/register/mentee/verify", response_model=TokenOut, summary="Verify a mentee's email code", dependencies=[limit("verify-code", 20, 60)], openapi_extra=errors(NO_PENDING_REGISTRATION=400, OTP_INVALID=400, OTP_NOT_FOUND=400, OTP_EXPIRED=400, OTP_TOO_MANY_ATTEMPTS=429))
def verify_mentee(body: VerifyCodeIn, db: Db, request: Request) -> TokenOut:
    """Step 2 of mentee sign-up: checks the code, sends the account for admin review and logs the mentee in."""
    user = accounts.verify_mentee_registration(db, body.email, body.code)
    return _token(db, user, request)


@router.post("/otp/resend", response_model=CodeSentOut, summary="Send a new email code", dependencies=[limit("send-code", 10, 600)], openapi_extra=errors(NO_PENDING_REGISTRATION=400, OTP_RESEND_TOO_SOON=429))
def resend_code(body: EmailIn, db: Db, background: BackgroundTasks) -> CodeSentOut:
    """For any sign-up still waiting for its code. Allowed once every 30 seconds; the new code replaces the old one."""
    return _code_sent(background, accounts.resend_code(db, body.email))


@router.post("/register/mentor/send-otp", response_model=CodeSentOut, summary="Email a mentor their code", dependencies=[limit("send-code", 10, 600)], openapi_extra=errors(EMAIL_TAKEN=409, OTP_RESEND_TOO_SOON=429))
def send_mentor_code(body: EmailIn, db: Db, background: BackgroundTasks) -> CodeSentOut:
    """Step 1 of mentor sign-up, for the "Send OTP" button: creates the account as PENDING_OTP and emails a code."""
    return _code_sent(background, accounts.start_mentor_registration(db, body.email))


@router.post("/register/mentor", status_code=201, response_model=TokenOut, summary="Complete mentor sign-up", dependencies=[limit("verify-code", 20, 60)], openapi_extra=errors(NO_PENDING_REGISTRATION=400, OTP_INVALID=400, OTP_NOT_FOUND=400, OTP_EXPIRED=400, INVALID_DOMAIN=422, INVALID_INDUSTRY=422, INVALID_TAG=422, OTP_TOO_MANY_ATTEMPTS=429))
def register_mentor(body: MentorRegistrationIn, db: Db, request: Request, background: BackgroundTasks) -> TokenOut:
    """Step 2 of mentor sign-up: checks the code, saves the profile, sends it for admin review and logs the mentor in.

    Without a password, a temporary one is emailed and the account must change it (D-02).
    """
    user, temporary_password = accounts.complete_mentor_registration(db, body)
    if temporary_password:
        background.add_task(
            send_email, temporary_password_email(user.email, first_name(user.full_name), temporary_password)
        )
    return _token(db, user, request)


@router.post("/login", response_model=TokenOut, summary="Log in", dependencies=[limit("login", 20, 60)], openapi_extra=errors(INVALID_CREDENTIALS=401, ACCOUNT_RESTRICTED=403, EMAIL_NOT_VERIFIED=403))
def login(body: LoginIn, db: Db, request: Request) -> TokenOut:
    """One login for mentees, mentors and admins. Restricted accounts are refused with the admin's reason."""
    user = accounts.authenticate(db, body.email, body.password)
    return _token(db, user, request, remember_me=body.remember_me)


@router.post("/logout", status_code=204, summary="Log out")
def logout(db: Db, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> Response:
    """Ends this login: its token stops working at once. Other devices stay logged in; changing the password ends
    every session. Always answers 204, even without a token or with an expired one, so the frontend can just forget it."""
    if credentials is not None:
        try:
            payload = decode_access_token(credentials.credentials)  # checks the signature, so only real tokens are stored
        except TokenError:
            return Response(status_code=204)
        if payload.get("jti"):
            db.merge(RevokedToken(jti=payload["jti"], expires_at=datetime.fromtimestamp(payload["exp"], UTC)))
            db.commit()
    return Response(status_code=204)


@router.get("/me", response_model=UserOut, summary="The logged-in user")
def me(user: CurrentUser, db: Db, request: Request) -> UserOut:
    return build_user_out(db, user, request)


@router.post("/change-password", response_model=TokenOut, summary="Change password", dependencies=[limit("change-password", 10, 600)], openapi_extra=errors(WRONG_PASSWORD=400))
def change_password(body: ChangePasswordIn, user: CurrentUser, db: Db, request: Request) -> TokenOut:
    """Returns a new token: the old ones stop working once the password changes."""
    accounts.change_password(db, user, body.current_password, body.new_password)
    return _token(db, user, request)
