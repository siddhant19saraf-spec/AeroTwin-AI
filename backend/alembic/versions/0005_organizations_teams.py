"""Add organizations, teams, and org/team scoping columns to users.

Revision ID: 0005
Revises: 0004
Create Date: 2026-07-31
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # ── Organizations (tenants) ─────────────────────────────────────
    op.create_table(
        "organizations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("slug", sa.String(100), nullable=False, unique=True, index=True),
        sa.Column("description", sa.String(1000), nullable=True),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default="true"),
        sa.Column("security_policy", postgresql.JSON, nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    # ── Teams ───────────────────────────────────────────────────────
    op.create_table(
        "teams",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.String(1000), nullable=True),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_foreign_key(
        "fk_teams_organization", "teams", "organizations", ["organization_id"], ["id"]
    )

    # ── Users: org/team scoping columns ─────────────────────────────
    op.add_column("users", sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=True, index=True))
    op.add_column("users", sa.Column("team_id", postgresql.UUID(as_uuid=True), nullable=True, index=True))
    op.create_foreign_key("fk_users_organization", "users", "organizations", ["organization_id"], ["id"])
    op.create_foreign_key("fk_users_team", "users", "teams", ["team_id"], ["id"])


def downgrade() -> None:
    op.drop_constraint("fk_users_team", "users", type_="foreignkey")
    op.drop_constraint("fk_users_organization", "users", type_="foreignkey")
    op.drop_column("users", "team_id")
    op.drop_column("users", "organization_id")
    op.drop_table("teams")
    op.drop_table("organizations")
