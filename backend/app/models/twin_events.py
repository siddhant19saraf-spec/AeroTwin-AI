"""Twin event and sync ORM models — DB-backed timeline, sync logs, health history."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSON
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDMixin


class TwinTimelineEvent(Base, UUIDMixin, TimestampMixin):
    """DB-backed timeline event for digital twin state changes."""

    tower_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("towers.id"), nullable=False, index=True
    )
    event_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str | None] = mapped_column(String(20), nullable=True)
    actor: Mapped[str | None] = mapped_column(String(100), nullable=True)
    details: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    related_entity_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    related_entity_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    twin_version: Mapped[int | None] = mapped_column(Integer, nullable=True)
    event_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )


class TwinSyncLog(Base, UUIDMixin, TimestampMixin):
    """Log entry for every digital twin synchronization operation."""

    tower_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("towers.id"), nullable=False, index=True
    )
    trigger_event: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="completed")
    health_score_before: Mapped[float | None] = mapped_column(Float, nullable=True)
    health_score_after: Mapped[float | None] = mapped_column(Float, nullable=True)
    risk_score_before: Mapped[float | None] = mapped_column(Float, nullable=True)
    risk_score_after: Mapped[float | None] = mapped_column(Float, nullable=True)
    version_before: Mapped[int | None] = mapped_column(Integer, nullable=True)
    version_after: Mapped[int | None] = mapped_column(Integer, nullable=True)
    defect_count: Mapped[int] = mapped_column(Integer, default=0)
    events_emitted: Mapped[list | None] = mapped_column(JSON, nullable=True)
    created_by_agent: Mapped[str | None] = mapped_column(String(100), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    duration_ms: Mapped[float | None] = mapped_column(Float, nullable=True)


class TwinHealthRecord(Base, UUIDMixin, TimestampMixin):
    """Historical health score record for trend analysis."""

    tower_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("towers.id"), nullable=False, index=True
    )
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)
    overall_status: Mapped[str] = mapped_column(String(20), nullable=False)
    structural_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    electrical_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    mechanical_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    environmental_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    communication_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    risk_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    risk_level: Mapped[str | None] = mapped_column(String(20), nullable=True)
    active_defect_count: Mapped[int] = mapped_column(Integer, default=0)
    twin_version: Mapped[int | None] = mapped_column(Integer, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
