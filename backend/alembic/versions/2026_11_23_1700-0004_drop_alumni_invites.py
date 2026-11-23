"""Drop the unused alumni_invites table.

Mentor sign-up stopped looking up alumni invites (P-79): any email can apply and the admin review decides. Nothing
reads or writes the table, so it goes. The downgrade recreates it exactly as 0001 made it (empty).

Revision ID: 0004
Revises: 0003
Create Date: 2026-11-23 17:00:00

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0004"
down_revision: Union[str, Sequence[str], None] = "0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_table("alumni_invites")


def downgrade() -> None:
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
