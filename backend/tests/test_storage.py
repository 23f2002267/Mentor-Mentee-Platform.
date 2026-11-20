"""Uploads are checked by their real content and kept inside the storage folder."""

import base64
import uuid

import pytest

from app.core.errors import AppError
from app.services.storage import (
    MAX_DOCUMENT_BYTES,
    MAX_PHOTO_BYTES,
    LocalStorage,
    StoredFile,
    clean_filename,
    detect_type,
    save_document,
    save_photo_from_data_url,
)

PDF = b"%PDF-1.4\nhello"
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 20
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 20


@pytest.fixture
def storage(tmp_path):
    return LocalStorage(tmp_path)


def data_url(raw: bytes, media: str = "image/png") -> str:
    return f"data:{media};base64,{base64.b64encode(raw).decode()}"


def test_types_are_detected_from_content():
    assert detect_type(PDF) == "application/pdf"
    assert detect_type(PNG) == "image/png"
    assert detect_type(JPEG) == "image/jpeg"
    assert detect_type(b"GIF89a....") == "image/gif"
    assert detect_type(b"RIFF\x00\x00\x00\x00WEBPVP8 ") == "image/webp"
    assert detect_type(b"<html>") is None


def test_a_valid_document_is_saved_under_its_user(storage):
    user_id = uuid.uuid4()

    stored = save_document(storage, user_id, PDF)

    assert stored.key.startswith(f"documents/{user_id}/") and stored.key.endswith(".pdf")
    assert storage.path(stored.key).read_bytes() == PDF
    assert (stored.content_type, stored.size_bytes) == ("application/pdf", len(PDF))


@pytest.mark.parametrize(
    ("data", "code"),
    [
        (b"", "INVALID_FILE"),
        (b"just text", "INVALID_FILE_TYPE"),
        (b"GIF89a....", "INVALID_FILE_TYPE"),
        (b"%PDF" + b"x" * MAX_DOCUMENT_BYTES, "FILE_TOO_LARGE"),
    ],
)
def test_bad_documents_are_refused(storage, data, code):
    with pytest.raises(AppError) as error:
        save_document(storage, uuid.uuid4(), data)
    assert error.value.code == code
    assert not any(storage.root.rglob("*.*"))


def test_a_photo_data_url_is_saved_with_a_random_name(storage):
    stored = save_photo_from_data_url(storage, data_url(PNG))

    assert stored.key.startswith("photos/") and stored.key.endswith(".png")
    assert len(stored.key.removeprefix("photos/").removesuffix(".png")) == 32
    assert storage.path(stored.key).read_bytes() == PNG


@pytest.mark.parametrize(
    ("value", "code"),
    [
        ("https://example.com/a.png", "INVALID_PHOTO"),
        ("data:text/plain;base64,aGVsbG8=", "INVALID_PHOTO"),
        ("data:image/png;base64,***", "INVALID_PHOTO"),
        (data_url(PDF), "INVALID_PHOTO"),
        (data_url(PNG + b"\x00" * MAX_PHOTO_BYTES), "PHOTO_TOO_LARGE"),
    ],
)
def test_bad_photos_are_refused(storage, value, code):
    with pytest.raises(AppError) as error:
        save_photo_from_data_url(storage, value)
    assert error.value.code == code


def test_keys_cannot_escape_the_storage_folder(storage):
    with pytest.raises(ValueError):
        storage.path("../outside.txt")


def test_delete_and_exists(storage):
    storage.save("photos/a.png", PNG)
    assert storage.exists("photos/a.png")
    storage.delete("photos/a.png")
    storage.delete("photos/a.png")  # deleting twice is fine
    assert not storage.exists("photos/a.png")


def test_uploaded_names_lose_any_folder_part():
    stored = StoredFile(key="documents/x/abc.pdf", content_type="application/pdf", size_bytes=1)

    assert clean_filename("C:\\Users\\me\\id card.pdf", stored) == "id card.pdf"
    assert clean_filename("../../etc/passwd", stored) == "passwd"
    assert clean_filename(None, stored) == "document.pdf"
    assert clean_filename("  ", stored) == "document.pdf"
