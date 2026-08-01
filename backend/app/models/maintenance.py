"""Maintenance Prediction ORM model."""

from sqlalchemy import JSON, Date, DateTime, ForeignKey, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, UUIDMixin


class MaintenancePrediction(Base, UUIDMixin):
    """Predicted maintenance needs for a tower component."""

    tower_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("towers.id"), nullable=False, index=True
    )
    component: Mapped[str] = mapped_column(String(100), nullable=False)
    rul_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    risk_score: Mapped[float | None] = mapped_column(Numeric(5, 2), nullable=True)
    confidence: Mapped[float | None] = mapped_column(Numeric(5, 4), nullable=True)
    next_recommended_date: Mapped[Date | None] = mapped_column(Date, nullable=True)
    model_version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    input_snapshot: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    generated_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
