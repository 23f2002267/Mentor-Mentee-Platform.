"""Database models, following ER v2 (details/er-v2.dbml).

Every model module is imported here, so Alembic and the tests see all tables.
Sprint 2 tables (end_requests, messages, capacity_requests, compliance_reports) are added in Sprint 2.
"""

from app.models.accounts import AdminAction, AlumniInvite, OtpCode, User, VerificationDocument
from app.models.matching import Escalation, Mentorship
from app.models.notifications import Notification
from app.models.profiles import (
    GuidanceCategory,
    MenteeGuidanceNeed,
    MenteeProfile,
    MentorProfile,
    Tag,
    mentee_interests,
    mentor_domains,
    mentor_tags,
)
from app.models.sessions import MentorshipSession, SessionFeedback, SessionLog

__all__ = [
    "AdminAction",
    "AlumniInvite",
    "Escalation",
    "GuidanceCategory",
    "MenteeGuidanceNeed",
    "MenteeProfile",
    "MentorProfile",
    "Mentorship",
    "MentorshipSession",
    "Notification",
    "OtpCode",
    "SessionFeedback",
    "SessionLog",
    "Tag",
    "User",
    "VerificationDocument",
    "mentee_interests",
    "mentor_domains",
    "mentor_tags",
]
