"""Serving uploaded files (S1-4).

Photos are public by their random link, because <img> tags can't send a login token. Verification
documents are admin-only: an admin asks for a short-lived signed link, which then opens in a new tab.
"""

import re
import time
import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Query, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.api.deps import AdminUser, Db, Storage
from app.api.openapi import errors
from app.core.config import get_settings
from app.core.errors import AppError
from app.core.tokens import check_document_link, sign_document_link
from app.models import VerificationDocument
from app.services.storage import PHOTO_TYPES

router = APIRouter(prefix="/files", tags=["Files"])

_PHOTO_NAME = re.compile(r"^[0-9a-f]{32}\.(jpg|png|gif|webp)$")
_PHOTO_MEDIA = {extension: media for media, extension in PHOTO_TYPES.items()}
_SAFE_HEADERS = {"X-Content-Type-Options": "nosniff"}


class DocumentLinkOut(BaseModel):
    url: str
    expires_at: datetime


@router.get("/photos/{filename}", name="get_photo", summary="A profile photo", response_class=FileResponse, openapi_extra=errors(NOT_FOUND=404))
def get_photo(filename: str, storage: Storage) -> FileResponse:
    key = f"photos/{filename}"
    if not _PHOTO_NAME.match(filename) or not storage.exists(key):
        raise AppError(404, "NOT_FOUND", "Photo not found.")
    return FileResponse(
        storage.path(key),
        media_type=_PHOTO_MEDIA["." + filename.rsplit(".", 1)[1]],
        headers={**_SAFE_HEADERS, "Cache-Control": "public, max-age=86400, immutable"},
    )


@router.get("/documents/{document_id}/link", response_model=DocumentLinkOut, summary="A link to view a document (admins)", openapi_extra=errors(NOT_FOUND=404))
def document_link(document_id: uuid.UUID, admin: AdminUser, db: Db, request: Request) -> DocumentLinkOut:
    """Returns a link that works for a few minutes, so the document can open in a new browser tab."""
    if db.get(VerificationDocument, document_id) is None:
        raise AppError(404, "NOT_FOUND", "Document not found.")
    expires = int(time.time()) + get_settings().document_link_minutes * 60
    url = request.url_for("download_document", document_id=str(document_id)).include_query_params(
        expires=expires, signature=sign_document_link(document_id, expires)
    )
    return DocumentLinkOut(url=str(url), expires_at=datetime.fromtimestamp(expires, UTC))


@router.get("/documents/{document_id}", name="download_document", summary="Open a document by signed link", response_class=FileResponse, openapi_extra=errors(LINK_EXPIRED=403, NOT_FOUND=404))
def download_document(
    document_id: uuid.UUID,
    db: Db,
    storage: Storage,
    expires: int = Query(),
    signature: str = Query(max_length=100),
) -> FileResponse:
    if not check_document_link(document_id, expires, signature):
        raise AppError(403, "LINK_EXPIRED", "This link has expired or isn't valid. Open the document again.")
    document = db.get(VerificationDocument, document_id)
    if document is None or not storage.exists(document.file_url):
        raise AppError(404, "NOT_FOUND", "Document not found.")
    return FileResponse(
        storage.path(document.file_url),
        media_type=document.file_type,
        filename=document.original_filename,
        content_disposition_type="inline",
        headers={**_SAFE_HEADERS, "Cache-Control": "private, no-store"},
    )
