"""
AeroTwin AI — Tower ORM Model

Represents a telecom tower or infrastructure asset being inspected.
Supports multiple tower types and geospatial location queries via PostGIS.
"""

from datetime import datetime

from sqlalchemy import JSON, Date, ForeignKey, Numeric, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, SoftDeleteMixin, TimestampMixin, UUIDMixin


class Tower(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    """Infrastructure asset (telecom tower) being monitored and inspected."""

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    tower_type: Mapped[str] = mapped_column(String(50), nullable=False)
    latitude: Mapped[float] = mapped_column(Numeric(10, 7), nullable=False)
    longitude: Mapped[float] = mapped_column(Numeric(10, 7), nullable=False)
    height: Mapped[float] = mapped_column(Numeric(8, 2), nullable=False)
    region: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)
    tower_metadata: Mapped[dict] = mapped_column("metadata", JSON, default=dict, nullable=False)
    twin_version: Mapped[int] = mapped_column(default=0, nullable=False)
    owner: Mapped[str | None] = mapped_column(String(255), nullable=True)
    installed_at: Mapped[datetime | None] = mapped_column(Date, nullable=True)
    created_by: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
