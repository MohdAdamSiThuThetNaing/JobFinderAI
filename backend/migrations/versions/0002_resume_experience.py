"""Persist candidate experience extracted from resumes.

Revision ID: 0002_resume_experience
Revises: 0001_initial
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_resume_experience"
down_revision: str | None = "0001_initial"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("experience_summary", sa.Text(), nullable=True),
    )
    op.add_column(
        "users",
        sa.Column("experience_years", sa.Numeric(4, 1), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("users", "experience_years")
    op.drop_column("users", "experience_summary")
