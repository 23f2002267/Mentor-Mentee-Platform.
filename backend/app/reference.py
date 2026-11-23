"""Fixed vocabularies shared with the frontend (frontend/src/constants/enums.js).

The guidance categories and tags are inserted into the database by the first migration.
That migration keeps its own copy of these lists, and a test checks the two stay identical.
"""

from app.models.enums import (
    AcademicLevel,
    EndReason,
    EscalationWants,
    Industry,
    MentorLogCategory,
    PrimaryCategory,
    RejectionReason,
    Sentiment,
    TagGroup,
)

# The frontend's labels for academic levels (AcademicLevel in enums.js).
ACADEMIC_LEVEL_LABELS: dict[AcademicLevel, str] = {
    AcademicLevel.DIPLOMA: "Diploma (Programming/Data Science)",
    AcademicLevel.BSC_DEGREE: "BSc Degree",
    AcademicLevel.BS_DEGREE: "BS Degree",
}

OTHER = "Other"

# Secondary options for each primary category, in the frontend's order. Every primary category
# also has an "Other" option; choosing it sends the mentee to manual matching (R-06).
SECONDARY_CATEGORIES: dict[PrimaryCategory, list[str]] = {
    PrimaryCategory.JOB_CAREER: ["Tech / AI", "Data Engineering", "Product", "Higher Studies / Masters", "Interview Prep"],
    PrimaryCategory.SKILL_ACQUISITION: ["Deep Learning", "Cloud / DevOps", "Full-Stack Web", "System Design"],
    PrimaryCategory.COURSE_ACADEMIC_PREP: ["Math / Stats Foundations", "Machine Learning Practice", "Electives"],
    PrimaryCategory.OTHER: [],
}

# Every guidance_categories row, in insert order.
GUIDANCE_CATEGORIES: list[tuple[PrimaryCategory, str]] = [
    (primary, name) for primary, names in SECONDARY_CATEGORIES.items() for name in [*names, OTHER]
]

# The tag vocabulary behind the "Find a mentor" filters.
TAGS: dict[TagGroup, list[str]] = {
    TagGroup.JOBS: ["Software", "Data science", "Product", "Core / Other"],
    TagGroup.SKILLS: ["Programming", "Communication", "Interviews"],
    TagGroup.STUDY: ["Masters", "PhD"],
}

# How a mentoring domain ticked at mentor sign-up maps onto tags (R-18).
DOMAIN_TO_TAGS: dict[str, list[str]] = {
    "Tech / AI": ["Software"],
    "Data Engineering": ["Data science"],
    "Product": ["Product"],
    "Higher Studies / Masters": ["Masters"],
    "Interview Prep": ["Interviews"],
    "Deep Learning": ["Data science", "Programming"],
    "Cloud / DevOps": ["Software", "Programming"],
    "Full-Stack Web": ["Software", "Programming"],
    "System Design": ["Software", "Programming"],
    "Math / Stats Foundations": ["Data science"],
    "Machine Learning Practice": ["Data science", "Programming"],
    "Electives": ["Core / Other"],
}

# The frontend sends industry labels. The database stores the enum keys (E-08).
INDUSTRY_BY_LABEL: dict[str, Industry] = {
    "Software": Industry.SOFTWARE,
    "Data Science": Industry.DATA_SCIENCE,
    "Finance": Industry.FINANCE,
    "Product": Industry.PRODUCT,
    "Design": Industry.DESIGN,
    "Research": Industry.RESEARCH,
    "Core Engineering": Industry.CORE_ENGINEERING,
    "Other": Industry.OTHER,
}
INDUSTRY_LABELS: dict[Industry, str] = {industry: label for label, industry in INDUSTRY_BY_LABEL.items()}

# The frontend's reject and restrict forms send these labels (RejectReasons in enums.js).
REJECTION_REASON_BY_LABEL: dict[str, RejectionReason] = {
    "Invalid proof": RejectionReason.INVALID_PROOF,
    "Incomplete details": RejectionReason.INCOMPLETE_DETAILS,
    "Other": RejectionReason.OTHER,
}
REJECTION_REASON_LABELS: dict[RejectionReason, str] = {reason: label for label, reason in REJECTION_REASON_BY_LABEL.items()}

ALL_TAGS: set[str] = {tag for names in TAGS.values() for tag in names}
MENTOR_DOMAINS: set[str] = {name for names in SECONDARY_CATEGORIES.values() for name in names}

# The frontend's labels for session feedback and meeting logs (Sentiment and MentorLogCategory in enums.js).
SENTIMENT_LABELS: dict[Sentiment, str] = {
    Sentiment.POSITIVE: "Positive",
    Sentiment.NEUTRAL: "Neutral",
    Sentiment.NEGATIVE: "Negative",
}
LOG_CATEGORY_LABELS: dict[MentorLogCategory, str] = {
    MentorLogCategory.POSITIVE: "Positive",
    MentorLogCategory.NEEDS_ATTENTION: "Needs Attention / Negative",
    MentorLogCategory.PROGRESS: "Overall Progress Tracking",
}

# The frontend's labels for end-of-mentorship reasons (EndReason in enums.js).
END_REASON_LABELS: dict[EndReason, str] = {
    EndReason.GOALS_COMPLETED: "Goals Successfully Completed",
    EndReason.SCOPE_MISMATCH: "Irreconcilable Scope Mismatch",
    EndReason.INACTIVE_COMMUNICATION: "Inactive Communication",
    EndReason.MENTOR_UNAVAILABLE: "Mentor Unavailable",
}

# What the person raising a conflict wants, as the frontend's conflict table shows it.
ESCALATION_WANTS_LABELS: dict[EscalationWants, str] = {
    EscalationWants.COMPLETION: "Completion",
    EscalationWants.CANCELLATION: "Cancellation",
    EscalationWants.CHANGE_MENTOR: "Change Mentor",
}
