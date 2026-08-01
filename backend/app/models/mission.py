"""Mission ORM model — drone flight mission."""

from sqlalchemy import JSON, DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDMixin


class Mission(Base, UUIDMixin, TimestampMixin):
    """A drone flight mission assigned to a tower."""

    tower_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("towers.id"), nullable=False, index=True
    )
    pilot_id: Mapped[UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="draft", index=True
    )
    waypoints: Mapped[dict] = mapped_column(JSON, nullable=False, default=list)
    flight_params: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    drone_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    scheduled_at: Mapped[DateTime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    started_at: Mapped[DateTime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[DateTime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
