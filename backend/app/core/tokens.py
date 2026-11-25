"""Signed tokens, using only Python's standard library.

- Login tokens are standard JWTs (HS256), sent as `Authorization: Bearer <token>`. Each carries a fingerprint
  of the user's password hash, so changing the password logs out every other device.
- Document links carry an expiry and a signature in the query string, so an admin can open a file in a new
  browser tab, where no login header can be sent.
"""

import base64
import hashlib
import hmac
import json
import time
import uuid
from datetime import UTC, datetime, timedelta

from app.core.config import get_settings


class TokenError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def _b64encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64decode(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _sign(message: bytes) -> bytes:
    return hmac.new(get_settings().secret_key.encode("utf-8"), message, hashlib.sha256).digest()


def password_fingerprint(password_hash: str | None) -> str:
    return hashlib.sha256((password_hash or "").encode("utf-8")).hexdigest()[:16]


def create_access_token(user_id: uuid.UUID, password_hash: str | None, lifetime: timedelta) -> tuple[str, datetime]:
    issued = int(time.time())
    expires = issued + int(lifetime.total_seconds())
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": str(user_id), "pwd": password_fingerprint(password_hash), "iat": issued, "exp": expires,
        "jti": uuid.uuid4().hex,  # names this one token, so logging out can end just this login
    }
    signing_input = ".".join(_b64encode(json.dumps(part, separators=(",", ":")).encode()) for part in (header, payload))
    token = f"{signing_input}.{_b64encode(_sign(signing_input.encode('ascii')))}"
    return token, datetime.fromtimestamp(expires, UTC)


def decode_access_token(token: str) -> dict:
    """Return the token's payload, or raise TokenError if it is damaged, forged or expired."""
    try:
        header_b64, payload_b64, signature_b64 = token.split(".")
        expected = _sign(f"{header_b64}.{payload_b64}".encode("ascii"))
        if not hmac.compare_digest(expected, _b64decode(signature_b64)):
            raise ValueError("bad signature")
        header = json.loads(_b64decode(header_b64))
        payload = json.loads(_b64decode(payload_b64))
        if header.get("alg") != "HS256" or not isinstance(payload.get("exp"), int):
            raise ValueError("unexpected token")
    except (ValueError, TypeError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise TokenError("INVALID_TOKEN", "Your login token is not valid. Please log in again.") from exc
    if payload["exp"] < time.time():
        raise TokenError("TOKEN_EXPIRED", "Your session has expired. Please log in again.")
    return payload


def sign_document_link(document_id: uuid.UUID, expires: int) -> str:
    return _b64encode(_sign(f"document:{document_id}:{expires}".encode("ascii")))


def check_document_link(document_id: uuid.UUID, expires: int, signature: str) -> bool:
    if expires < time.time():
        return False
    try:
        return hmac.compare_digest(sign_document_link(document_id, expires), signature)
    except (TypeError, ValueError):
        return False
