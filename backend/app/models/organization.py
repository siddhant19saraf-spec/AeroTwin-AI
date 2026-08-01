"""
AeroTwin AI — Organization & Team ORM Models

Multi-tenancy foundations: organizations group users, teams subgroup
organizations. Access decisions combine RBAC roles with organization/team
attributes via the ABAC enforcer (subject attributes user.organization,
user.team).
"""

from uuid import uuid4

from sqlalchemy import JSON, Boolean, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDMixin


class Organization(Base, UUIDMixin, TimestampMixin):
    """A tenant organization that owns users, towers, and missions."""

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    security_policy: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)


class Team(Base, UUIDMixin, TimestampMixin):
    """A team within an organization (e.g. North Region Ops)."""

    organization_id: Mapped[uuid4] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
