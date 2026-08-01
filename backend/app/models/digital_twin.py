"""Digital Twin ORM model — versioned tower state snapshots."""

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, UUIDMixin


class DigitalTwinState(Base, UUIDMixin):
    """A versioned snapshot of a tower's digital twin state."""

    __table_args__ = (
        UniqueConstraint("tower_id", "version", name="uq_twin_tower_version"),
    )

    tower_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("towers.id"), nullable=False, index=True
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    snapshot: Mapped[dict] = mapped_column(JSON, nullable=False)
    delta: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    health_score: Mapped[float | None] = mapped_column(Numeric(5, 2), nullable=True)
    risk_score: Mapped[float | None] = mapped_column(Numeric(5, 2), nullable=True)
    risk_level: Mapped[str | None] = mapped_column(String(20), nullable=True)
    component_scores: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_by_agent: Mapped[str | None] = mapped_column(String(100), nullable=True)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
