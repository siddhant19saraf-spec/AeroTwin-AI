"""Create prediction/forecast/recommendation/risk history tables.

Revision ID: 0002
Revises: 0001
Create Date: 2026-07-25
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # ── Prediction History ────────────────────────────────────────────
    op.create_table(
        "prediction_history",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("tower_id", postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("component", sa.String(100), nullable=False),
        sa.Column("prediction_type", sa.String(30), nullable=False, index=True),
        sa.Column("predicted_value", sa.Numeric(12, 4), nullable=True),
        sa.Column("actual_value", sa.Numeric(12, 4), nullable=True),
        sa.Column("confidence_score", sa.Numeric(5, 4), nullable=True),
        sa.Column("model_version", sa.String(50), nullable=True),
        sa.Column("predictor_name", sa.String(50), nullable=True),
        sa.Column("input_features_hash", sa.String(64), nullable=True),
        sa.Column("input_snapshot", postgresql.JSON, nullable=True),
        sa.Column("details", postgresql.JSON, nullable=True),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_foreign_key(
        "fk_prediction_history_tower", "prediction_history", "towers",
        ["tower_id"], ["id"],
    )

    # ── Forecast History ──────────────────────────────────────────────
    op.create_table(
        "forecast_history",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("tower_id", postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("forecast_type", sa.String(20), nullable=False),
        sa.Column("interval_days", sa.Integer, nullable=False),
        sa.Column("predicted_value", sa.Numeric(6, 2), nullable=False),
        sa.Column("confidence_score", sa.Numeric(5, 4), nullable=True),
        sa.Column("key_drivers", postgresql.JSON, nullable=True),
        sa.Column("forecast_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_foreign_key(
        "fk_forecast_history_tower", "forecast_history", "towers",
        ["tower_id"], ["id"],
    )

    # ── Recommendation History ────────────────────────────────────────
    op.create_table(
        "recommendation_history",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("tower_id", postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("component", sa.String(100), nullable=False),
        sa.Column("priority", sa.String(20), nullable=False),
        sa.Column("recommendation_text", sa.Text, nullable=False),
        sa.Column("recommended_action", sa.String(200), nullable=False),
        sa.Column("window_start", sa.DateTime(timezone=True), nullable=True),
        sa.Column("window_end", sa.DateTime(timezone=True), nullable=True),
        sa.Column("estimated_duration_hours", sa.Numeric(6, 1), nullable=True),
        sa.Column("required_skills", postgresql.JSON, nullable=True),
        sa.Column("replacement_parts", postgresql.JSON, nullable=True),
        sa.Column("reasoning", sa.Text, nullable=True),
        sa.Column("is_executed", sa.Boolean, server_default="false", nullable=True),
        sa.Column("executed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_foreign_key(
        "fk_recommendation_history_tower", "recommendation_history", "towers",
        ["tower_id"], ["id"],
    )

    # ── Risk History ──────────────────────────────────────────────────
    op.create_table(
        "risk_history",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("tower_id", postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("risk_score", sa.Numeric(6, 2), nullable=False),
        sa.Column("risk_level", sa.String(20), nullable=False),
        sa.Column("health_score", sa.Numeric(6, 2), nullable=True),
        sa.Column("defect_count", sa.Integer, nullable=True),
        sa.Column("overdue_maintenance_count", sa.Integer, nullable=True),
        sa.Column("contributing_factors", postgresql.JSON, nullable=True),
        sa.Column("forecasted_risk_scores", postgresql.JSON, nullable=True),
        sa.Column("model_version", sa.String(50), nullable=True),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_foreign_key(
        "fk_risk_history_tower", "risk_history", "towers",
        ["tower_id"], ["id"],
    )


def downgrade() -> None:
    op.drop_table("risk_history")
    op.drop_table("recommendation_history")
    op.drop_table("forecast_history")
    op.drop_table("prediction_history")
