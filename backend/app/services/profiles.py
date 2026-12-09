"""Profile editing, resubmitting after a rejection, and uploading more documents (S1-5)."""

import uuid

from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ValidationError
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models import MenteeGuidanceNeed, MenteeProfile, MentorProfile, User, VerificationDocument
from app.models.enums import AccountStatus, DocumentType, PrimaryCategory, UserRole
from app.reference import OTHER
from app.schemas.profiles import MenteeProfileChanges, MentorProfileChanges, ProfileUpdateIn
from app.services.accounts import category, industry_from_label, mentor_domains, tags_named
from app.services.matching import has_other_need, queue_for_manual_matching
from app.services.notifications import admin_review_link, notify_admins
from app.services.storage import LocalStorage, clean_filename, save_document, save_photo_from_data_url

MAX_DOCUMENTS_PER_ACCOUNT = 10
MENTEE_DOCUMENT_TYPES = {DocumentType.STUDENT_ID, DocumentType.ADMISSION_LETTER}
MENTOR_DOCUMENT_TYPES = {DocumentType.DEGREE_CERTIFICATE, DocumentType.ALUMNI_ID, DocumentType.OFFER_LETTER, DocumentType.OTHER}


def _validate_profile(model: type[BaseModel], data: dict) -> BaseModel:
    try:
        return model.model_validate(data)
    except ValidationError as exc:
        raise RequestValidationError(
            [{**error, "loc": ("body", "profile", *error["loc"])} for error in exc.errors()]
        ) from exc


def _apply_photo(storage: LocalStorage, user: User, value: str | None) -> tuple[str | None, str | None]:
    """A data URL is a new photo, null removes it, and anything else (the link sent back unchanged) keeps it.

    Returns (new file, old file). Neither is deleted here: the old file goes only once the change is saved,
    and the new one only if saving fails (V-14).
    """
    if value is not None and not value.startswith("data:"):
        return None, None
    old = user.photo_url
    new = save_photo_from_data_url(storage, value).key if value is not None else None
    user.photo_url = new
    return new, old


def replace_needs(session: Session, profile: MenteeProfile, needs: list[tuple[PrimaryCategory, str, bool]]) -> None:
    """Replace a mentee's needs. Exactly one must be primary (R-17)."""
    if len(needs) == 1:
        needs = [(needs[0][0], needs[0][1], True)]
    if sum(is_primary for _, _, is_primary in needs) != 1:
        raise AppError(422, "ONE_PRIMARY_NEED", "Choose exactly one primary need.")
    categories = [
        (category(session, primary, OTHER if primary == PrimaryCategory.OTHER else name), is_primary)
        for primary, name, is_primary in needs
    ]
    if len({c.id for c, _ in categories}) != len(categories):
        raise AppError(422, "DUPLICATE_NEED", "Each need can only be listed once.")
    # Remove the old needs first: the one-primary rule would otherwise see two primaries for a moment.
    profile.needs.clear()
    session.flush()
    profile.needs.extend(MenteeGuidanceNeed(category=c, is_primary=is_primary) for c, is_primary in categories)


def _update_mentee(session: Session, profile: MenteeProfile, changes: MenteeProfileChanges) -> None:
    sent = changes.model_fields_set
    if changes.academic_level is not None:
        profile.academic_level = changes.academic_level
    if changes.needs is not None:
        replace_needs(session, profile, [(n.primary, n.name, n.is_primary) for n in changes.needs])
        if not has_other_need(profile) and "other_description" not in sent:
            profile.other_description = None  # the "Other" text no longer applies (V-18)
    if "other_description" in sent:
        profile.other_description = (changes.other_description or "").strip() or None
    if changes.interests is not None:
        profile.interests = tags_named(session, changes.interests)
    if "about" in sent:
        profile.about = (changes.about or "").strip() or None
    if changes.needs is not None and profile.user.status == AccountStatus.VERIFIED:
        # Switching to "Other" after approval also needs a manual pairing, as at approval (V-18, R-06).
        queue_for_manual_matching(session, profile)


def _update_mentor(session: Session, profile: MentorProfile, changes: MentorProfileChanges) -> None:
    sent = changes.model_fields_set
    if changes.current_role is not None:
        profile.current_position = changes.current_role
    if changes.industry is not None:
        profile.industry = industry_from_label(changes.industry)
    if changes.years_experience is not None:
        profile.years_experience = changes.years_experience
    if changes.tags is not None:
        profile.tags = tags_named(session, changes.tags)
    if changes.profile_url is not None:
        profile.profile_url = changes.profile_url
    if "availability" in sent:
        profile.availability = (changes.availability or "").strip() or None
    if "about" in sent:
        profile.about = (changes.about or "").strip() or None
    if changes.domains is not None:
        profile.domains = mentor_domains(session, changes.domains)


def update_profile(session: Session, storage: LocalStorage, user: User, changes: ProfileUpdateIn) -> None:
    if user.role == UserRole.ADMIN and changes.profile is not None:
        raise AppError(400, "NO_PROFILE", "Admin accounts have no mentee or mentor profile.")
    profile_changes = None
    if changes.profile is not None:
        model = MenteeProfileChanges if user.role == UserRole.MENTEE else MentorProfileChanges
        profile_changes = _validate_profile(model, changes.profile)

    if changes.full_name is not None:
        user.full_name = changes.full_name
    if profile_changes is not None:
        if user.role == UserRole.MENTEE:
            _update_mentee(session, user.mentee_profile, profile_changes)
        else:
            _update_mentor(session, user.mentor_profile, profile_changes)
    new_photo = old_photo = None
    if "photo" in changes.model_fields_set:
        new_photo, old_photo = _apply_photo(storage, user, changes.photo)
    try:
        session.commit()
    except Exception:
        if new_photo:
            storage.delete(new_photo)
        raise
    if old_photo:
        storage.delete(old_photo)


def resubmit(session: Session, user: User) -> None:
    """A rejected applicant sends their details for review again (R-08)."""
    if user.status != AccountStatus.REJECTED:
        raise AppError(409, "NOT_REJECTED", "Only a rejected registration can be sent for review again.")
    user.status = AccountStatus.UNDER_REVIEW
    notify_admins(session, f"{user.full_name} updated their details and resubmitted.", admin_review_link(user))
    session.commit()


def _check_documents_open(user: User) -> None:
    """Documents change only after a rejection, so what an admin reviewed or approved stays as it was (issue #11)."""
    if user.status != AccountStatus.REJECTED:
        raise AppError(409, "NOT_REJECTED", "Documents can be changed only while your registration is rejected.")


def delete_document(session: Session, storage: LocalStorage, user: User, document_id: uuid.UUID) -> None:
    document = next((d for d in user.documents if d.id == document_id), None)
    if document is None:  # someone else's document looks the same as a missing one
        raise AppError(404, "NOT_FOUND", "Document not found.")
    _check_documents_open(user)
    if user.role == UserRole.MENTEE and len(user.documents) == 1:
        raise AppError(409, "LAST_DOCUMENT", "Upload the new document first, then delete this one. An admin needs one to review.")
    session.delete(document)
    user.documents.remove(document)
    session.commit()
    storage.delete(document.file_url)  # only once the row is gone, so a failed commit loses no file


def add_document(
    session: Session,
    storage: LocalStorage,
    user: User,
    data: bytes,
    filename: str | None,
    document_type: DocumentType | None,
) -> VerificationDocument:
    if user.role == UserRole.MENTEE:
        allowed, default = MENTEE_DOCUMENT_TYPES, DocumentType.STUDENT_ID
    elif user.role == UserRole.MENTOR:
        allowed, default = MENTOR_DOCUMENT_TYPES, DocumentType.OTHER
    else:
        raise AppError(400, "NO_PROFILE", "Admin accounts don't upload verification documents.")
    _check_documents_open(user)
    document_type = document_type or default
    if document_type not in allowed:
        raise AppError(422, "INVALID_DOCUMENT_TYPE", "That kind of document isn't accepted for this account.")
    if len(user.documents) >= MAX_DOCUMENTS_PER_ACCOUNT:  # V-15
        raise AppError(
            409,
            "TOO_MANY_DOCUMENTS",
            f"An account can hold at most {MAX_DOCUMENTS_PER_ACCOUNT} documents. Delete one first.",
        )
    stored = save_document(storage, user.id, data)
    document = VerificationDocument(
        user=user,
        document_type=document_type,
        file_url=stored.key,
        original_filename=clean_filename(filename, stored),
        file_type=stored.content_type,
        size_bytes=stored.size_bytes,
    )
    try:
        session.add(document)
        session.commit()
    except Exception:
        storage.delete(stored.key)
        raise
    return document
