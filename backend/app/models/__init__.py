"""Database models, following ER v2 (details/er-v2.dbml).

Every model module is imported here, so Alembic and the tests see all tables.
Sprint 2 tables come from migrations 0002 (end_requests, messages, capacity_requests) and 0003 (compliance_reports);
0004 dropped the unused alumni_invites table; 0005 added revoked_tokens (logout).
"""

from app.models.accounts import AdminAction, ComplianceReport, OtpCode, RevokedToken, User, VerificationDocument
from app.models.matching import CapacityRequest, EndRequest, Escalation, Mentorship
from app.models.messaging import Message, Notification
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
    "CapacityRequest",
    "ComplianceReport",
    "EndRequest",
    "Escalation",
    "GuidanceCategory",
    "MenteeGuidanceNeed",
    "MenteeProfile",
    "MentorProfile",
    "Mentorship",
    "MentorshipSession",
    "Message",
    "Notification",
    "OtpCode",
    "RevokedToken",
    "SessionFeedback",
    "SessionLog",
    "Tag",
    "User",
    "VerificationDocument",
    "mentee_interests",
    "mentor_domains",
    "mentor_tags",
]
