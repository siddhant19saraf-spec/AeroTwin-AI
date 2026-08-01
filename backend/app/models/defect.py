"""Defect ORM model — infrastructure defects detected during inspection."""

from sqlalchemy import DateTime, ForeignKey, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDMixin


class Defect(Base, UUIDMixin, TimestampMixin):
    """A defect detected on a tower component during inspection."""

    inspection_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("inspections.id"), nullable=False, index=True
    )
    tower_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("towers.id"), nullable=False, index=True
    )
    image_id: Mapped[UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("inspection_images.id"), nullable=True
    )
    component: Mapped[str] = mapped_column(String(100), nullable=False)
    defect_type: Mapped[str] = mapped_column(String(100), nullable=False)
    severity: Mapped[str] = mapped_column(
        String(10), nullable=False, default="medium", index=True
    )
    confidence_score: Mapped[float] = mapped_column(Numeric(5, 4), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    ai_metadata: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="open", index=True
    )
    resolved_at: Mapped[DateTime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_by: Mapped[UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
