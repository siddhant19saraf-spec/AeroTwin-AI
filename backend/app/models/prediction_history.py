"""Prediction history ORM models — tracks all predictions, forecasts, recommendations, and risk assessments."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID as PyUUID

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDMixin


class PredictionHistory(Base, UUIDMixin, TimestampMixin):
    """Stores every prediction made by the engine for audit/history."""

    tower_id: Mapped[PyUUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("towers.id"), nullable=False, index=True
    )
    component: Mapped[str] = mapped_column(String(100), nullable=False)
    prediction_type: Mapped[str] = mapped_column(
        String(30), nullable=False, index=True
    )
    predicted_value: Mapped[Decimal | None] = mapped_column(Numeric(12, 4), nullable=True)
    actual_value: Mapped[Decimal | None] = mapped_column(Numeric(12, 4), nullable=True)
    confidence_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 4), nullable=True)
    model_version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    predictor_name: Mapped[str | None] = mapped_column(String(50), nullable=True)
    input_features_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    input_snapshot: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    details: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )


class ForecastHistory(Base, UUIDMixin, TimestampMixin):
    """Stores forecast history for health and risk across intervals."""

    tower_id: Mapped[PyUUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("towers.id"), nullable=False, index=True
    )
    forecast_type: Mapped[str] = mapped_column(
        String(20), nullable=False, comment="health or risk"
    )
    interval_days: Mapped[int] = mapped_column(Integer, nullable=False)
    predicted_value: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    confidence_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 4), nullable=True)
    key_drivers: Mapped[list | None] = mapped_column(JSON, nullable=True)
    forecast_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )


class RecommendationHistory(Base, UUIDMixin, TimestampMixin):
    """Stores all generated maintenance recommendations."""

    tower_id: Mapped[PyUUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("towers.id"), nullable=False, index=True
    )
    component: Mapped[str] = mapped_column(String(100), nullable=False)
    priority: Mapped[str] = mapped_column(String(20), nullable=False)
    recommendation_text: Mapped[str] = mapped_column(Text, nullable=False)
    recommended_action: Mapped[str] = mapped_column(String(200), nullable=False)
    window_start: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    window_end: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    estimated_duration_hours: Mapped[float | None] = mapped_column(
        Numeric(6, 1), nullable=True
    )
    required_skills: Mapped[list | None] = mapped_column(JSON, nullable=True)
    replacement_parts: Mapped[list | None] = mapped_column(JSON, nullable=True)
    reasoning: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_executed: Mapped[bool | None] = mapped_column(default=False)
    executed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class RiskHistory(Base, UUIDMixin, TimestampMixin):
    """Stores risk assessment history for tracking risk over time."""

    tower_id: Mapped[PyUUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("towers.id"), nullable=False, index=True
    )
    risk_score: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    risk_level: Mapped[str] = mapped_column(String(20), nullable=False)
    health_score: Mapped[Decimal | None] = mapped_column(Numeric(6, 2), nullable=True)
    defect_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    overdue_maintenance_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    contributing_factors: Mapped[list | None] = mapped_column(JSON, nullable=True)
    forecasted_risk_scores: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    model_version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
