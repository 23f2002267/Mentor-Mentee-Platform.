"""Sprint 2 schema: end requests, chat messages and extra-capacity prompts.

Adds end_requests (S2-5), messages (S2-9), capacity_requests (S2-8) and escalations.end_request_id, which
links a CONFLICT to the end request behind it (C-12). compliance_reports waits for S2-11.

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-23 09:00:00

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0002"
down_revision: Union[str, Sequence[str], None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ENUM_TYPES = ["end_reason", "end_request_status", "capacity_request_status"]


def upgrade() -> None:
    op.create_table(
        "end_requests",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("mentorship_id", sa.Uuid(), nullable=False),
        sa.Column("initiated_by", sa.Uuid(), nullable=False),
        sa.Column(
            "reason",
            sa.Enum(
                "GOALS_COMPLETED", "SCOPE_MISMATCH", "INACTIVE_COMMUNICATION", "MENTOR_UNAVAILABLE", name="end_reason"
            ),
            nullable=False,
        ),
        sa.Column("exit_feedback", sa.Text(), nullable=False),
        sa.Column("requested_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("confirm_deadline", sa.DateTime(timezone=True), nullable=True),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("response_feedback", sa.Text(), nullable=True),
        sa.Column(
            "status",
            sa.Enum("PENDING", "CONFIRMED", "WITHDRAWN", "DISPUTED", "AUTO_ESCALATED", name="end_request_status"),
            server_default="PENDING",
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["initiated_by"], ["users.id"], name=op.f("fk_end_requests_initiated_by_users"), ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["mentorship_id"],
            ["mentorships.id"],
            name=op.f("fk_end_requests_mentorship_id_mentorships"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_end_requests")),
    )
    op.create_index("ix_end_requests_mentorship_id_status", "end_requests", ["mentorship_id", "status"], unique=False)
    op.create_index(
        "ix_end_requests_status_confirm_deadline", "end_requests", ["status", "confirm_deadline"], unique=False
    )
    # One PENDING end request per mentorship (R-15).
    op.create_index(
        "uq_end_requests_one_pending_per_mentorship",
        "end_requests",
        ["mentorship_id"],
        unique=True,
        postgresql_where=sa.text("status = 'PENDING'"),
    )

    op.add_column("escalations", sa.Column("end_request_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        op.f("fk_escalations_end_request_id_end_requests"),
        "escalations",
        "end_requests",
        ["end_request_id"],
        ["id"],
        ondelete="RESTRICT",
    )

    op.create_table(
        "messages",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("mentorship_id", sa.Uuid(), nullable=False),
        sa.Column("sender_id", sa.Uuid(), nullable=False),
        sa.Column("body", sa.String(length=1000), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["mentorship_id"], ["mentorships.id"], name=op.f("fk_messages_mentorship_id_mentorships"), ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["sender_id"], ["users.id"], name=op.f("fk_messages_sender_id_users"), ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_messages")),
    )
    op.create_index("ix_messages_mentorship_id_created_at", "messages", ["mentorship_id", "created_at"], unique=False)

    op.create_table(
        "capacity_requests",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("mentor_id", sa.Uuid(), nullable=False),
        sa.Column("requested_by", sa.Uuid(), nullable=True),
        sa.Column(
            "status",
            sa.Enum("PENDING", "ACCEPTED", "DECLINED", name="capacity_request_status"),
            server_default="PENDING",
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("responded_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["mentor_id"],
            ["mentor_profiles.user_id"],
            name=op.f("fk_capacity_requests_mentor_id_mentor_profiles"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["requested_by"], ["users.id"], name=op.f("fk_capacity_requests_requested_by_users"), ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_capacity_requests")),
    )
    op.create_index("ix_capacity_requests_mentor_id_status", "capacity_requests", ["mentor_id", "status"], unique=False)
    # One open prompt per mentor.
    op.create_index(
        "uq_capacity_requests_one_pending_per_mentor",
        "capacity_requests",
        ["mentor_id"],
        unique=True,
        postgresql_where=sa.text("status = 'PENDING'"),
    )


def downgrade() -> None:
    op.drop_table("capacity_requests")
    op.drop_table("messages")
    op.drop_constraint(op.f("fk_escalations_end_request_id_end_requests"), "escalations", type_="foreignkey")
    op.drop_column("escalations", "end_request_id")
    op.drop_table("end_requests")
    for enum_type in ENUM_TYPES:
        op.execute(f"DROP TYPE {enum_type}")
