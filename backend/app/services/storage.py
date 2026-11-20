"""File storage for uploaded documents and profile photos (S1-4).

Files live on local disk under STORAGE_DIR:
- documents/<user id>/<random name> - student IDs and mentor proofs. Served only to admins, through
  short-lived signed links.
- photos/<random name> - profile photos. Served to anyone who has the link, because <img> tags can't send
  a login token. The random 32-character name keeps them unguessable.

A file's type is checked from its first bytes, not from its name or the browser's claim.
"""

import base64
import binascii
import re
import secrets
import uuid
from dataclasses import dataclass
from pathlib import Path

from app.core.config import get_settings
from app.core.errors import AppError

MAX_DOCUMENT_BYTES = 5 * 1024 * 1024
MAX_PHOTO_BYTES = 1024 * 1024

DOCUMENT_TYPES = {"application/pdf": ".pdf", "image/jpeg": ".jpg", "image/png": ".png"}
PHOTO_TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/gif": ".gif", "image/webp": ".webp"}


def detect_type(data: bytes) -> str | None:
    """The file's real type, from its first bytes."""
    if data.startswith(b"%PDF-"):
        return "application/pdf"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


@dataclass
class StoredFile:
    key: str
    content_type: str
    size_bytes: int


class LocalStorage:
    def __init__(self, root: Path) -> None:
        self.root = root.resolve()

    def path(self, key: str) -> Path:
        path = (self.root / key).resolve()
        if not path.is_relative_to(self.root):
            raise ValueError(f"Storage key escapes the storage folder: {key}")
        return path

    def save(self, key: str, data: bytes) -> None:
        path = self.path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def exists(self, key: str) -> bool:
        return self.path(key).is_file()

    def delete(self, key: str) -> None:
        self.path(key).unlink(missing_ok=True)


def clean_filename(name: str | None, stored: StoredFile) -> str:
    """The uploaded file's own name, without any folder part, for showing to admins. Never used as a path."""
    base = re.split(r"[\\/]", name or "")[-1].strip()
    base = re.sub(r"[\x00-\x1f]", "", base)[:200]
    return base or "document" + stored.key[stored.key.rfind(".") :]


def get_storage() -> LocalStorage:
    return LocalStorage(get_settings().storage_dir)


def save_document(storage: LocalStorage, user_id: uuid.UUID, data: bytes) -> StoredFile:
    if not data:
        raise AppError(422, "INVALID_FILE", "The file is empty.")
    if len(data) > MAX_DOCUMENT_BYTES:
        raise AppError(422, "FILE_TOO_LARGE", "That file is larger than 5 MB.")
    content_type = detect_type(data)
    if content_type not in DOCUMENT_TYPES:
        raise AppError(422, "INVALID_FILE_TYPE", "Use a PDF, JPG or PNG file.")
    key = f"documents/{user_id}/{secrets.token_hex(16)}{DOCUMENT_TYPES[content_type]}"
    storage.save(key, data)
    return StoredFile(key=key, content_type=content_type, size_bytes=len(data))


def save_photo_from_data_url(storage: LocalStorage, data_url: str) -> StoredFile:
    """Save a photo sent the way the frontend sends it: a data URL such as "data:image/png;base64,...."."""
    header, _, encoded = data_url.partition(",")
    if not header.startswith("data:image/") or not header.endswith(";base64") or not encoded:
        raise AppError(422, "INVALID_PHOTO", "Send the photo as an image data URL.")
    try:
        data = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise AppError(422, "INVALID_PHOTO", "The photo data is damaged.") from exc
    if len(data) > MAX_PHOTO_BYTES:
        raise AppError(422, "PHOTO_TOO_LARGE", "Choose an image smaller than 1 MB.")
    content_type = detect_type(data)
    if content_type not in PHOTO_TYPES:
        raise AppError(422, "INVALID_PHOTO", "Use a JPG, PNG, GIF or WebP image.")
    key = f"photos/{secrets.token_hex(16)}{PHOTO_TYPES[content_type]}"
    storage.save(key, data)
    return StoredFile(key=key, content_type=content_type, size_bytes=len(data))
