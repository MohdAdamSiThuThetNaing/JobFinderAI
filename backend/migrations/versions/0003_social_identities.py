"""Persist external sign-in identities.

Revision ID: 0003_social_identities
Revises: 0002_resume_experience
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_social_identities"
down_revision: str | None = "0002_resume_experience"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "social_identities",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("provider", sa.String(length=24), nullable=False),
        sa.Column("provider_subject", sa.String(length=255), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "provider",
            "provider_subject",
            name="uq_social_identities_provider_subject",
        ),
    )
    op.create_index(
        "ix_social_identities_user_id",
        "social_identities",
        ["user_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_social_identities_user_id", table_name="social_identities")
    op.drop_table("social_identities")
