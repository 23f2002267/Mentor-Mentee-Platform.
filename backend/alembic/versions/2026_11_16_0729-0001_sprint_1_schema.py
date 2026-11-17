"""Sprint 1 schema: every ER v2 table except the Sprint 2 ones, plus the fixed categories and tags.

Creates 19 tables: accounts and verification, profiles, guidance categories and tags, mentorships,
escalations, notifications, and the session tables built ahead of plan (P-17). Left for the Sprint 2
migration: end_requests, messages, capacity_requests, compliance_reports and escalations.end_request_id.

The table operations were rendered from the models by Alembic's own renderer (no database was available
to autogenerate against), then the reference rows and the enum-type drops were added by hand.

Edited on 2026-11-16, before this migration had ever been applied to any database: added the lowercase
check on alumni_invites.email (review finding V-10). Once a migration has been applied, change the schema
with a new migration instead.

Revision ID: 0001
Revises:
Create Date: 2026-11-16 07:29:22.321970

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0001"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Copied from app/reference.py on purpose: a migration must not change when app code changes later.
# tests/test_models.py checks the two copies are identical.
GUIDANCE_CATEGORIES = [
    ("JOB_CAREER", "Tech / AI"),
    ("JOB_CAREER", "Data Engineering"),
    ("JOB_CAREER", "Product"),
    ("JOB_CAREER", "Higher Studies / Masters"),
    ("JOB_CAREER", "Interview Prep"),
    ("JOB_CAREER", "Other"),
    ("SKILL_ACQUISITION", "Deep Learning"),
    ("SKILL_ACQUISITION", "Cloud / DevOps"),
    ("SKILL_ACQUISITION", "Full-Stack Web"),
    ("SKILL_ACQUISITION", "System Design"),
    ("SKILL_ACQUISITION", "Other"),
    ("COURSE_ACADEMIC_PREP", "Math / Stats Foundations"),
    ("COURSE_ACADEMIC_PREP", "Machine Learning Practice"),
    ("COURSE_ACADEMIC_PREP", "Electives"),
    ("COURSE_ACADEMIC_PREP", "Other"),
    ("OTHER", "Other"),
]

TAGS = [
    ("JOBS", "Software"),
    ("JOBS", "Data science"),
    ("JOBS", "Product"),
    ("JOBS", "Core / Other"),
    ("SKILLS", "Programming"),
    ("SKILLS", "Communication"),
    ("SKILLS", "Interviews"),
    ("STUDY", "Masters"),
    ("STUDY", "PhD"),
]

# PostgreSQL enum types created by this migration. Dropping the tables doesn't drop them.
ENUM_TYPES = [
    "primary_category",
    "tag_group",
    "user_role",
    "account_status",
    "academic_level",
    "industry",
    "otp_purpose",
    "document_type",
    "mentorship_status",
    "escalation_type",
    "escalation_wants",
    "escalation_status",
    "session_status",
    "admin_action",
    "rejection_reason",
    "sentiment",
    "mentor_log_category",
]


def upgrade() -> None:
    op.create_table(
        "guidance_categories",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column(
            "primary_category",
            sa.Enum("JOB_CAREER", "SKILL_ACQUISITION", "COURSE_ACADEMIC_PREP", "OTHER", name="primary_category"),
            nullable=False,
        ),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_guidance_categories")),
        sa.UniqueConstraint("primary_category", "name", name="uq_guidance_categories_primary_category_name"),
    )
    op.create_table(
        "tags",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=40), nullable=False),
        sa.Column("tag_group", sa.Enum("JOBS", "SKILLS", "STUDY", name="tag_group"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tags")),
        sa.UniqueConstraint("name", name=op.f("uq_tags_name")),
    )
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=True),
        sa.Column("must_change_password", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("role", sa.Enum("MENTEE", "MENTOR", "ADMIN", name="user_role"), nullable=False),
        sa.Column(
            "status",
            sa.Enum("PENDING_OTP", "UNDER_REVIEW", "VERIFIED", "REJECTED", "RESTRICTED", name="account_status"),
            nullable=False,
        ),
        sa.Column("photo_url", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("email = lower(email)", name=op.f("ck_users_email_lowercase")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("email", name=op.f("uq_users_email")),
    )
    op.create_index("ix_users_role_status", "users", ["role", "status"], unique=False)
    op.create_table(
        "alumni_invites",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("graduation_year", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=True),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("email = lower(email)", name=op.f("ck_alumni_invites_email_lowercase")),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_alumni_invites_user_id_users"), ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_alumni_invites")),
        sa.UniqueConstraint("email", name=op.f("uq_alumni_invites_email")),
        sa.UniqueConstraint("user_id", name=op.f("uq_alumni_invites_user_id")),
    )
    op.create_table(
        "mentee_profiles",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("roll_number", sa.String(length=20), nullable=False),
        sa.Column(
            "academic_level", sa.Enum("DIPLOMA", "BSC_DEGREE", "BS_DEGREE", name="academic_level"), nullable=False
        ),
        sa.Column("other_description", sa.String(length=500), nullable=True),
        sa.Column("about", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_mentee_profiles_user_id_users"), ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("user_id", name=op.f("pk_mentee_profiles")),
        sa.UniqueConstraint("roll_number", name=op.f("uq_mentee_profiles_roll_number")),
    )
    op.create_table(
        "mentor_profiles",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("graduation_year", sa.Integer(), nullable=False),
        sa.Column("current_position", sa.String(length=150), nullable=False),
        sa.Column(
            "industry",
            sa.Enum(
                "SOFTWARE",
                "DATA_SCIENCE",
                "FINANCE",
                "PRODUCT",
                "DESIGN",
                "RESEARCH",
                "CORE_ENGINEERING",
                "OTHER",
                name="industry",
            ),
            server_default="OTHER",
            nullable=False,
        ),
        sa.Column("profile_url", sa.String(length=500), nullable=False),
        sa.Column("years_experience", sa.Integer(), nullable=False),
        sa.Column("capacity", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("about", sa.Text(), nullable=True),
        sa.Column("availability", sa.String(length=150), nullable=True),
        sa.CheckConstraint("capacity >= 1", name=op.f("ck_mentor_profiles_capacity_at_least_one")),
        sa.CheckConstraint("years_experience >= 0", name=op.f("ck_mentor_profiles_years_experience_not_negative")),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_mentor_profiles_user_id_users"), ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("user_id", name=op.f("pk_mentor_profiles")),
    )
    op.create_table(
        "notifications",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("message", sa.String(length=300), nullable=False),
        sa.Column("link", sa.String(length=200), nullable=True),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_notifications_user_id_users"), ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_notifications")),
    )
    op.create_index("ix_notifications_user_id_created_at", "notifications", ["user_id", "created_at"], unique=False)
    op.create_table(
        "otp_codes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("code_hash", sa.String(length=255), nullable=False),
        sa.Column("purpose", sa.Enum("REGISTRATION", "PASSWORD_RESET", name="otp_purpose"), nullable=False),
        sa.Column("attempts", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_otp_codes_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_otp_codes")),
    )
    op.create_index("ix_otp_codes_expires_at", "otp_codes", ["expires_at"], unique=False)
    op.create_index("ix_otp_codes_user_id_purpose", "otp_codes", ["user_id", "purpose"], unique=False)
    op.create_table(
        "verification_documents",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column(
            "document_type",
            sa.Enum(
                "STUDENT_ID",
                "ADMISSION_LETTER",
                "DEGREE_CERTIFICATE",
                "ALUMNI_ID",
                "OFFER_LETTER",
                "OTHER",
                name="document_type",
            ),
            nullable=False,
        ),
        sa.Column("file_url", sa.String(length=500), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("file_type", sa.String(length=100), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("uploaded_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_verification_documents_user_id_users"), ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_verification_documents")),
    )
    op.create_index("ix_verification_documents_user_id", "verification_documents", ["user_id"], unique=False)
    op.create_table(
        "mentee_guidance_needs",
        sa.Column("mentee_id", sa.Uuid(), nullable=False),
        sa.Column("category_id", sa.Integer(), nullable=False),
        sa.Column("is_primary", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.ForeignKeyConstraint(
            ["category_id"],
            ["guidance_categories.id"],
            name=op.f("fk_mentee_guidance_needs_category_id_guidance_categories"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["mentee_id"],
            ["mentee_profiles.user_id"],
            name=op.f("fk_mentee_guidance_needs_mentee_id_mentee_profiles"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("mentee_id", "category_id", name=op.f("pk_mentee_guidance_needs")),
    )
    op.create_index(
        "uq_mentee_guidance_needs_one_primary",
        "mentee_guidance_needs",
        ["mentee_id"],
        unique=True,
        postgresql_where=sa.text("is_primary"),
    )
    op.create_table(
        "mentee_interests",
        sa.Column("mentee_id", sa.Uuid(), nullable=False),
        sa.Column("tag_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["mentee_id"],
            ["mentee_profiles.user_id"],
            name=op.f("fk_mentee_interests_mentee_id_mentee_profiles"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(["tag_id"], ["tags.id"], name=op.f("fk_mentee_interests_tag_id_tags"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("mentee_id", "tag_id", name=op.f("pk_mentee_interests")),
    )
    op.create_table(
        "mentor_domains",
        sa.Column("mentor_id", sa.Uuid(), nullable=False),
        sa.Column("category_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["category_id"],
            ["guidance_categories.id"],
            name=op.f("fk_mentor_domains_category_id_guidance_categories"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["mentor_id"],
            ["mentor_profiles.user_id"],
            name=op.f("fk_mentor_domains_mentor_id_mentor_profiles"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("mentor_id", "category_id", name=op.f("pk_mentor_domains")),
    )
    op.create_table(
        "mentor_tags",
        sa.Column("mentor_id", sa.Uuid(), nullable=False),
        sa.Column("tag_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["mentor_id"],
            ["mentor_profiles.user_id"],
            name=op.f("fk_mentor_tags_mentor_id_mentor_profiles"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(["tag_id"], ["tags.id"], name=op.f("fk_mentor_tags_tag_id_tags"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("mentor_id", "tag_id", name=op.f("pk_mentor_tags")),
    )
    op.create_table(
        "mentorships",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("mentee_id", sa.Uuid(), nullable=False),
        sa.Column("mentor_id", sa.Uuid(), nullable=False),
        sa.Column("assigned_by", sa.Uuid(), nullable=True),
        sa.Column(
            "status",
            sa.Enum("REQUESTED", "ACTIVE", "DECLINED", "WITHDRAWN", "ENDED", name="mentorship_status"),
            server_default="REQUESTED",
            nullable=False,
        ),
        sa.Column("message", sa.String(length=200), nullable=True),
        sa.Column("requested_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("responded_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["assigned_by"], ["users.id"], name=op.f("fk_mentorships_assigned_by_users"), ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["mentee_id"],
            ["mentee_profiles.user_id"],
            name=op.f("fk_mentorships_mentee_id_mentee_profiles"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["mentor_id"],
            ["mentor_profiles.user_id"],
            name=op.f("fk_mentorships_mentor_id_mentor_profiles"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_mentorships")),
    )
    op.create_index("ix_mentorships_mentee_id_status", "mentorships", ["mentee_id", "status"], unique=False)
    op.create_index("ix_mentorships_mentor_id_status", "mentorships", ["mentor_id", "status"], unique=False)
    # One ACTIVE mentorship per mentee (R-01).
    op.create_index(
        "uq_mentorships_one_active_per_mentee",
        "mentorships",
        ["mentee_id"],
        unique=True,
        postgresql_where=sa.text("status = 'ACTIVE'"),
    )
    # No second open request to the same mentor (R-02).
    op.create_index(
        "uq_mentorships_one_open_request_per_pair",
        "mentorships",
        ["mentee_id", "mentor_id"],
        unique=True,
        postgresql_where=sa.text("status = 'REQUESTED'"),
    )
    op.create_table(
        "escalations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("type", sa.Enum("STALLED", "CONFLICT", name="escalation_type"), nullable=False),
        sa.Column("mentee_id", sa.Uuid(), nullable=False),
        sa.Column("mentorship_id", sa.Uuid(), nullable=True),
        sa.Column("author_id", sa.Uuid(), nullable=False),
        sa.Column("requested_topic", sa.String(length=150), nullable=True),
        sa.Column("reason", sa.String(length=150), nullable=True),
        sa.Column(
            "wants", sa.Enum("COMPLETION", "CANCELLATION", "CHANGE_MENTOR", name="escalation_wants"), nullable=True
        ),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column(
            "status",
            sa.Enum("OPEN", "RESOLVED", "REJECTED", name="escalation_status"),
            server_default="OPEN",
            nullable=False,
        ),
        sa.Column("resolved_by", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["author_id"], ["users.id"], name=op.f("fk_escalations_author_id_users"), ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["mentee_id"],
            ["mentee_profiles.user_id"],
            name=op.f("fk_escalations_mentee_id_mentee_profiles"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["mentorship_id"],
            ["mentorships.id"],
            name=op.f("fk_escalations_mentorship_id_mentorships"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["resolved_by"], ["users.id"], name=op.f("fk_escalations_resolved_by_users"), ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_escalations")),
    )
    op.create_index(
        "ix_escalations_type_status_created_at", "escalations", ["type", "status", "created_at"], unique=False
    )
    # One OPEN stalled request per mentee (R-16).
    op.create_index(
        "uq_escalations_one_open_stalled_per_mentee",
        "escalations",
        ["mentee_id"],
        unique=True,
        postgresql_where=sa.text("type = 'STALLED' AND status = 'OPEN'"),
    )
    op.create_table(
        "sessions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("mentorship_id", sa.Uuid(), nullable=False),
        sa.Column("topic", sa.String(length=150), nullable=False),
        sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("duration_mins", sa.Integer(), server_default=sa.text("60"), nullable=False),
        sa.Column("meeting_link", sa.String(length=500), nullable=False),
        sa.Column("agenda", sa.Text(), nullable=True),
        sa.Column(
            "status",
            sa.Enum("SCHEDULED", "COMPLETED", "CANCELLED", name="session_status"),
            server_default="SCHEDULED",
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("duration_mins > 0", name=op.f("ck_sessions_duration_positive")),
        sa.ForeignKeyConstraint(
            ["mentorship_id"], ["mentorships.id"], name=op.f("fk_sessions_mentorship_id_mentorships"), ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sessions")),
    )
    op.create_index(
        "ix_sessions_mentorship_id_scheduled_at", "sessions", ["mentorship_id", "scheduled_at"], unique=False
    )
    op.create_table(
        "admin_actions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("admin_id", sa.Uuid(), nullable=False),
        sa.Column("target_user_id", sa.Uuid(), nullable=False),
        sa.Column(
            "action",
            sa.Enum(
                "APPROVE",
                "REJECT",
                "RESTRICT",
                "LIFT_RESTRICTION",
                "ASSIGN_MENTOR",
                "RESOLVE_CONFLICT",
                "REJECT_ESCALATION",
                name="admin_action",
            ),
            nullable=False,
        ),
        sa.Column(
            "reason", sa.Enum("INVALID_PROOF", "INCOMPLETE_DETAILS", "OTHER", name="rejection_reason"), nullable=True
        ),
        sa.Column("feedback", sa.Text(), nullable=True),
        sa.Column("escalation_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["admin_id"], ["users.id"], name=op.f("fk_admin_actions_admin_id_users"), ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["escalation_id"],
            ["escalations.id"],
            name=op.f("fk_admin_actions_escalation_id_escalations"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["target_user_id"], ["users.id"], name=op.f("fk_admin_actions_target_user_id_users"), ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_admin_actions")),
    )
    op.create_index(
        "ix_admin_actions_target_user_id_created_at", "admin_actions", ["target_user_id", "created_at"], unique=False
    )
    op.create_table(
        "session_feedback",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("sentiment", sa.Enum("POSITIVE", "NEUTRAL", "NEGATIVE", name="sentiment"), nullable=False),
        sa.Column("comment", sa.Text(), nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["session_id"], ["sessions.id"], name=op.f("fk_session_feedback_session_id_sessions"), ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_session_feedback")),
        sa.UniqueConstraint("session_id", name=op.f("uq_session_feedback_session_id")),
    )
    op.create_table(
        "session_logs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("meeting_number", sa.Integer(), nullable=False),
        sa.Column(
            "category", sa.Enum("POSITIVE", "NEEDS_ATTENTION", "PROGRESS", name="mentor_log_category"), nullable=False
        ),
        sa.Column("notes", sa.Text(), nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("meeting_number >= 1", name=op.f("ck_session_logs_meeting_number_positive")),
        sa.ForeignKeyConstraint(
            ["session_id"], ["sessions.id"], name=op.f("fk_session_logs_session_id_sessions"), ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_session_logs")),
        sa.UniqueConstraint("session_id", name=op.f("uq_session_logs_session_id")),
    )

    # Fixed reference rows, needed in every environment, not only for demos.
    categories = sa.table(
        "guidance_categories",
        sa.column("primary_category", postgresql.ENUM(name="primary_category", create_type=False)),
        sa.column("name", sa.String),
    )
    op.bulk_insert(categories, [{"primary_category": primary, "name": name} for primary, name in GUIDANCE_CATEGORIES])
    tags = sa.table(
        "tags",
        sa.column("tag_group", postgresql.ENUM(name="tag_group", create_type=False)),
        sa.column("name", sa.String),
    )
    op.bulk_insert(tags, [{"tag_group": group, "name": name} for group, name in TAGS])


def downgrade() -> None:
    # Dropping a table also drops its indexes.
    for table in [
        "session_logs",
        "session_feedback",
        "admin_actions",
        "sessions",
        "escalations",
        "mentorships",
        "mentor_tags",
        "mentor_domains",
        "mentee_interests",
        "mentee_guidance_needs",
        "verification_documents",
        "otp_codes",
        "notifications",
        "mentor_profiles",
        "mentee_profiles",
        "alumni_invites",
        "users",
        "tags",
        "guidance_categories",
    ]:
        op.drop_table(table)
    for enum_type in ENUM_TYPES:
        op.execute(f"DROP TYPE {enum_type}")
