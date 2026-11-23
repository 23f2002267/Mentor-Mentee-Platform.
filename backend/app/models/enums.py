"""Enum types shared by the database models and the API.

Values match ER v2 (details/er-v2.dbml). Each enum becomes a PostgreSQL enum type with the name given
next to it in the models. Sprint 2 enums (end requests, capacity requests, reports) are added with their tables.
"""

from enum import StrEnum


class UserRole(StrEnum):
    MENTEE = "MENTEE"
    MENTOR = "MENTOR"
    ADMIN = "ADMIN"


class AccountStatus(StrEnum):
    PENDING_OTP = "PENDING_OTP"
    UNDER_REVIEW = "UNDER_REVIEW"
    VERIFIED = "VERIFIED"
    REJECTED = "REJECTED"
    RESTRICTED = "RESTRICTED"


class AcademicLevel(StrEnum):
    DIPLOMA = "DIPLOMA"
    BSC_DEGREE = "BSC_DEGREE"
    BS_DEGREE = "BS_DEGREE"


class PrimaryCategory(StrEnum):
    JOB_CAREER = "JOB_CAREER"
    SKILL_ACQUISITION = "SKILL_ACQUISITION"
    COURSE_ACADEMIC_PREP = "COURSE_ACADEMIC_PREP"
    OTHER = "OTHER"


class OtpPurpose(StrEnum):
    REGISTRATION = "REGISTRATION"
    PASSWORD_RESET = "PASSWORD_RESET"  # reserved until D-04 is decided


class DocumentType(StrEnum):
    STUDENT_ID = "STUDENT_ID"
    ADMISSION_LETTER = "ADMISSION_LETTER"
    DEGREE_CERTIFICATE = "DEGREE_CERTIFICATE"
    ALUMNI_ID = "ALUMNI_ID"
    OFFER_LETTER = "OFFER_LETTER"
    OTHER = "OTHER"


class AdminActionType(StrEnum):
    APPROVE = "APPROVE"
    REJECT = "REJECT"
    RESTRICT = "RESTRICT"
    LIFT_RESTRICTION = "LIFT_RESTRICTION"
    ASSIGN_MENTOR = "ASSIGN_MENTOR"
    RESOLVE_CONFLICT = "RESOLVE_CONFLICT"
    REJECT_ESCALATION = "REJECT_ESCALATION"


class RejectionReason(StrEnum):
    INVALID_PROOF = "INVALID_PROOF"
    INCOMPLETE_DETAILS = "INCOMPLETE_DETAILS"
    OTHER = "OTHER"


class Industry(StrEnum):
    SOFTWARE = "SOFTWARE"
    DATA_SCIENCE = "DATA_SCIENCE"
    FINANCE = "FINANCE"
    PRODUCT = "PRODUCT"
    DESIGN = "DESIGN"
    RESEARCH = "RESEARCH"
    CORE_ENGINEERING = "CORE_ENGINEERING"
    OTHER = "OTHER"


class TagGroup(StrEnum):
    JOBS = "JOBS"
    SKILLS = "SKILLS"
    STUDY = "STUDY"


class MentorshipStatus(StrEnum):
    REQUESTED = "REQUESTED"
    ACTIVE = "ACTIVE"
    DECLINED = "DECLINED"
    WITHDRAWN = "WITHDRAWN"
    ENDED = "ENDED"


class SessionStatus(StrEnum):
    SCHEDULED = "SCHEDULED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"  # set when its mentorship ends; scheduling and rescheduling by hand is still open (X-08)


class Sentiment(StrEnum):
    POSITIVE = "POSITIVE"
    NEUTRAL = "NEUTRAL"
    NEGATIVE = "NEGATIVE"


class MentorLogCategory(StrEnum):
    POSITIVE = "POSITIVE"
    NEEDS_ATTENTION = "NEEDS_ATTENTION"
    PROGRESS = "PROGRESS"


class EscalationType(StrEnum):
    STALLED = "STALLED"
    CONFLICT = "CONFLICT"


class EscalationStatus(StrEnum):
    OPEN = "OPEN"
    RESOLVED = "RESOLVED"
    REJECTED = "REJECTED"


class EscalationWants(StrEnum):
    COMPLETION = "COMPLETION"
    CANCELLATION = "CANCELLATION"
    CHANGE_MENTOR = "CHANGE_MENTOR"


# Sprint 2


class EndReason(StrEnum):
    GOALS_COMPLETED = "GOALS_COMPLETED"
    SCOPE_MISMATCH = "SCOPE_MISMATCH"
    INACTIVE_COMMUNICATION = "INACTIVE_COMMUNICATION"
    MENTOR_UNAVAILABLE = "MENTOR_UNAVAILABLE"


class EndRequestStatus(StrEnum):
    PENDING = "PENDING"
    CONFIRMED = "CONFIRMED"
    WITHDRAWN = "WITHDRAWN"
    DISPUTED = "DISPUTED"
    AUTO_ESCALATED = "AUTO_ESCALATED"


class CapacityRequestStatus(StrEnum):
    PENDING = "PENDING"
    ACCEPTED = "ACCEPTED"
    DECLINED = "DECLINED"


class ReportStatus(StrEnum):
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    DONE = "DONE"
    FAILED = "FAILED"
