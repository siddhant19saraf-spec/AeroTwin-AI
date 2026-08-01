"""Add google_sub column to users for Google OAuth account linking.

Revision ID: 0006
Revises: 0005
Create Date: 2026-07-31
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("google_sub", sa.String(255), nullable=True, unique=True, index=True),
    )


def downgrade() -> None:
    op.drop_column("users", "google_sub")
