"""Login tokens and document links can't be forged, altered or reused after they expire."""

import time
import uuid
from datetime import timedelta

import pytest

from app.core.tokens import (
    TokenError,
    check_document_link,
    create_access_token,
    decode_access_token,
    password_fingerprint,
    sign_document_link,
)

USER_ID = uuid.uuid4()


def test_a_fresh_token_decodes_to_its_user():
    token, expires_at = create_access_token(USER_ID, "scrypt$hash", timedelta(hours=1))

    payload = decode_access_token(token)

    assert payload["sub"] == str(USER_ID)
    assert payload["pwd"] == password_fingerprint("scrypt$hash")
    assert expires_at.timestamp() == payload["exp"]


def test_an_altered_token_is_rejected():
    token, _ = create_access_token(USER_ID, "scrypt$hash", timedelta(hours=1))
    header, payload, signature = token.split(".")
    other, _ = create_access_token(uuid.uuid4(), "scrypt$hash", timedelta(hours=1))

    with pytest.raises(TokenError) as error:
        decode_access_token(f"{header}.{other.split('.')[1]}.{signature}")
    assert error.value.code == "INVALID_TOKEN"


@pytest.mark.parametrize("token", ["", "abc", "a.b.c", "x.y", "....."])
def test_garbage_is_rejected(token):
    with pytest.raises(TokenError) as error:
        decode_access_token(token)
    assert error.value.code == "INVALID_TOKEN"


def test_an_expired_token_is_rejected():
    token, _ = create_access_token(USER_ID, "scrypt$hash", timedelta(seconds=-1))

    with pytest.raises(TokenError) as error:
        decode_access_token(token)
    assert error.value.code == "TOKEN_EXPIRED"


def test_changing_the_password_changes_the_fingerprint():
    assert password_fingerprint("scrypt$old") != password_fingerprint("scrypt$new")


def test_document_links_work_until_they_expire():
    document_id = uuid.uuid4()
    expires = int(time.time()) + 60
    signature = sign_document_link(document_id, expires)

    assert check_document_link(document_id, expires, signature)
    assert not check_document_link(uuid.uuid4(), expires, signature)
    assert not check_document_link(document_id, expires + 1, signature)
    assert not check_document_link(document_id, expires, "forged")
    past = int(time.time()) - 1
    assert not check_document_link(document_id, past, sign_document_link(document_id, past))
