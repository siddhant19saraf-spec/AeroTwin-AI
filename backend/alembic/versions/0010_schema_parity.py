"""Schema parity — auth columns, camera/vision/twin tables, prediction history.

Phase D16: Release validation. Fixes model/migration drift found by the
release audit. Tests were masking this drift because they build the schema
from ORM models (Base.metadata.create_all) instead of migrations.

- Adds the six auth columns declared on the User model since Phase 12 but
  never migrated (password_hash, is_email_verified, mfa_enabled,
  mfa_secret, failed_login_attempts, locked_until) — without these,
  /auth/login, registration, MFA and account lockout crash with
  UndefinedColumn on a migrated database.
- Creates the 10 camera/vision/twin tables declared in models but never
  migrated (medias, camera_configs, vision_inspections, vision_detections,
  vision_annotated_images, vision_queue_items, vision_timeline_events,
  twin_timeline_events, twin_sync_logs, twin_health_records).
- Creates the 4 prediction-history tables under their model-derived names
  (prediction_historys, forecast_historys, recommendation_historys,
  risk_historys). Migration 0002 created singular-named legacy tables
  (prediction_history etc.) that no model uses; they are left untouched.

Revision ID: 0010
Revises: 0009
Create Date: 2026-08-01
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0010"
down_revision: str | None = "0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _uuid() -> sa.UUID:
    return sa.dialects.postgresql.UUID(as_uuid=True)


def _now() -> sa.text:
    return sa.text("now()")


def _timestamp_cols() -> list[sa.Column]:
    return [
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=_now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=_now(), nullable=False),
    ]


def upgrade() -> None:
    # ── User auth columns (Phase 12 model, never migrated) ────────────────
    op.add_column("users", sa.Column("password_hash", sa.String(255), nullable=True))
    op.add_column(
        "users",
        sa.Column("is_email_verified", sa.Boolean(), server_default="false", nullable=False),
    )
    op.add_column(
        "users",
        sa.Column("mfa_enabled", sa.Boolean(), server_default="false", nullable=False),
    )
    op.add_column("users", sa.Column("mfa_secret", sa.String(64), nullable=True))
    op.add_column(
        "users",
        sa.Column("failed_login_attempts", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column("users", sa.Column("locked_until", sa.DateTime(timezone=True), nullable=True))

    # ── Media & camera config ─────────────────────────────────────────────
    op.create_table(
        "medias",
        sa.Column("id", _uuid(), nullable=False),
        sa.Column("filename", sa.String(500), nullable=False),
        sa.Column("original_filename", sa.String(500), nullable=False),
        sa.Column("file_path", sa.String(1000), nullable=False),
        sa.Column("thumbnail_path", sa.String(1000), nullable=True),
        sa.Column("media_type", sa.String(10), nullable=False, server_default="image"),
        sa.Column("status", sa.String(20), nullable=False, server_default="capturing"),
        sa.Column("file_size_bytes", sa.BigInteger(), nullable=False, server_default="0"),
        sa.Column("checksum", sa.String(128), nullable=True),
        sa.Column("checksum_algorithm", sa.String(20), nullable=False, server_default="sha256"),
        sa.Column("width", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("height", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("duration_seconds", sa.Float(), nullable=True),
        sa.Column("format", sa.String(10), nullable=False, server_default="jpg"),
        sa.Column("mission_id", sa.String(100), nullable=True),
        sa.Column("mission_folder", sa.String(255), nullable=True),
        sa.Column("drone_id", sa.String(100), nullable=False, server_default="default"),
        sa.Column("camera_id", sa.String(100), nullable=False, server_default="default"),
        sa.Column("capture_mode", sa.String(20), nullable=False, server_default="manual"),
        sa.Column("waypoint_index", sa.Integer(), nullable=True),
        sa.Column("latitude", sa.Float(), nullable=False, server_default="0"),
        sa.Column("longitude", sa.Float(), nullable=False, server_default="0"),
        sa.Column("altitude", sa.Float(), nullable=False, server_default="0"),
        sa.Column("relative_altitude", sa.Float(), nullable=False, server_default="0"),
        sa.Column("heading", sa.Float(), nullable=False, server_default="0"),
        sa.Column("pitch", sa.Float(), nullable=False, server_default="0"),
        sa.Column("roll", sa.Float(), nullable=False, server_default="0"),
        sa.Column("yaw", sa.Float(), nullable=False, server_default="0"),
        sa.Column("ground_speed", sa.Float(), nullable=False, server_default="0"),
        sa.Column("gps_fix", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("satellite_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("battery_percent", sa.Float(), nullable=False, server_default="0"),
        sa.Column("flight_mode", sa.String(50), nullable=False, server_default="unknown"),
        sa.Column("weather_temperature", sa.Float(), nullable=True),
        sa.Column("weather_humidity", sa.Float(), nullable=True),
        sa.Column("weather_wind_speed", sa.Float(), nullable=True),
        sa.Column("weather_condition", sa.String(100), nullable=True),
        sa.Column("tags", sa.JSON(), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.Column("captured_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("uploaded_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("retention_until", sa.DateTime(timezone=True), nullable=True),
        * _timestamp_cols(),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_medias_filename", "medias", ["filename"], unique=False)
    op.create_index("ix_medias_mission_id", "medias", ["mission_id"], unique=False)
    op.create_index("ix_medias_captured_at", "medias", ["captured_at"], unique=False)

    op.create_table(
        "camera_configs",
        sa.Column("id", _uuid(), nullable=False),
        sa.Column("name", sa.String(255), nullable=False, server_default="Default Camera"),
        sa.Column("drone_id", sa.String(100), nullable=False, server_default="default"),
        sa.Column("resolution_width", sa.Integer(), nullable=False, server_default="3840"),
        sa.Column("resolution_height", sa.Integer(), nullable=False, server_default="2160"),
        sa.Column("frame_rate", sa.Integer(), nullable=False, server_default="30"),
        sa.Column("exposure_mode", sa.String(50), nullable=False, server_default="auto"),
        sa.Column("white_balance", sa.String(50), nullable=False, server_default="auto"),
        sa.Column("iso", sa.Integer(), nullable=False, server_default="100"),
        sa.Column("quality", sa.String(20), nullable=False, server_default="high"),
        sa.Column("format", sa.String(10), nullable=False, server_default="jpg"),
        sa.Column("burst_count", sa.Integer(), nullable=False, server_default="5"),
        sa.Column("auto_capture_interval_s", sa.Float(), nullable=False, server_default="5"),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default="true"),
        * _timestamp_cols(),
        sa.PrimaryKeyConstraint("id"),
    )

    # ── Vision engine tables ──────────────────────────────────────────────
    op.create_table(
        "vision_inspections",
        sa.Column("id", _uuid(), nullable=False),
        sa.Column("image_path", sa.String(1000), nullable=False),
        sa.Column("original_filename", sa.String(500), nullable=False),
        sa.Column("image_width", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("image_height", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("format", sa.String(10), nullable=False, server_default="jpg"),
        sa.Column("mission_id", _uuid(), sa.ForeignKey("missions.id"), nullable=True),
        sa.Column("tower_id", _uuid(), sa.ForeignKey("towers.id"), nullable=True),
        sa.Column("drone_id", sa.String(100), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("total_defects", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("overall_risk_score", sa.Float(), nullable=False, server_default="0"),
        sa.Column("average_confidence", sa.Float(), nullable=False, server_default="0"),
        sa.Column("processing_time_ms", sa.Float(), nullable=True),
        sa.Column("detector_used", sa.String(100), nullable=False, server_default="yolo"),
        sa.Column("model_version", sa.String(50), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("inspected_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        * _timestamp_cols(),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_vision_inspections_status", "vision_inspections", ["status"], unique=False)
    op.create_index("ix_vision_inspections_tower_id", "vision_inspections", ["tower_id"], unique=False)
    op.create_index("ix_vision_inspections_mission_id", "vision_inspections", ["mission_id"], unique=False)

    op.create_table(
        "vision_detections",
        sa.Column("id", _uuid(), nullable=False),
        sa.Column(
            "vision_inspection_id",
            _uuid(),
            sa.ForeignKey("vision_inspections.id"),
            nullable=False,
        ),
        sa.Column("defect_type", sa.String(50), nullable=False),
        sa.Column("severity", sa.String(20), nullable=False),
        sa.Column("component_category", sa.String(50), nullable=False),
        sa.Column("confidence_score", sa.Float(), nullable=False),
        sa.Column("risk_score", sa.Float(), nullable=True),
        sa.Column("repair_priority", sa.String(20), nullable=False, server_default="monitor"),
        sa.Column("requires_manual_review", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("explanation", sa.Text(), nullable=True),
        sa.Column("recommendation", sa.Text(), nullable=True),
        sa.Column("bbox_x_min", sa.Float(), nullable=False, server_default="0"),
        sa.Column("bbox_y_min", sa.Float(), nullable=False, server_default="0"),
        sa.Column("bbox_x_max", sa.Float(), nullable=False, server_default="0"),
        sa.Column("bbox_y_max", sa.Float(), nullable=False, server_default="0"),
        sa.Column("segmentation_mask", sa.JSON(), nullable=True),
        sa.Column("image_width", sa.Integer(), nullable=True),
        sa.Column("image_height", sa.Integer(), nullable=True),
        * _timestamp_cols(),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_vision_detections_vision_inspection_id", "vision_detections", ["vision_inspection_id"], unique=False
    )
    op.create_index("ix_vision_detections_defect_type", "vision_detections", ["defect_type"], unique=False)
    op.create_index("ix_vision_detections_severity", "vision_detections", ["severity"], unique=False)

    op.create_table(
        "vision_annotated_images",
        sa.Column("id", _uuid(), nullable=False),
        sa.Column(
            "vision_inspection_id",
            _uuid(),
            sa.ForeignKey("vision_inspections.id"),
            nullable=False,
        ),
        sa.Column("file_path", sa.String(1000), nullable=False),
        sa.Column("annotation_style", sa.String(50), nullable=False, server_default="bounding_boxes"),
        sa.Column("severity_filter", sa.String(20), nullable=True),
        sa.Column("show_labels", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("show_confidence", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        * _timestamp_cols(),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_vision_annotated_images_vision_inspection_id",
        "vision_annotated_images",
        ["vision_inspection_id"],
        unique=False,
    )

    op.create_table(
        "vision_queue_items",
        sa.Column("id", _uuid(), nullable=False),
        sa.Column("image_path", sa.String(1000), nullable=False),
        sa.Column("original_filename", sa.String(500), nullable=False),
        sa.Column("mission_id", _uuid(), nullable=True),
        sa.Column("tower_id", _uuid(), nullable=True),
        sa.Column("detector", sa.String(100), nullable=False, server_default="yolo"),
        sa.Column("status", sa.String(20), nullable=False, server_default="queued"),
        sa.Column("retry_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("max_retries", sa.Integer(), nullable=False, server_default="3"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("vision_inspection_id", _uuid(), nullable=True),
        sa.Column("processing_started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("priority", sa.Integer(), nullable=False, server_default="0"),
        * _timestamp_cols(),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_vision_queue_items_status", "vision_queue_items", ["status"], unique=False)

    op.create_table(
        "vision_timeline_events",
        sa.Column("id", _uuid(), nullable=False),
        sa.Column(
            "vision_inspection_id",
            _uuid(),
            sa.ForeignKey("vision_inspections.id"),
            nullable=False,
        ),
        sa.Column("event_type", sa.String(50), nullable=False),
        sa.Column("description", sa.String(500), nullable=False),
        sa.Column("details", sa.JSON(), nullable=True),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        * _timestamp_cols(),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_vision_timeline_events_vision_inspection_id",
        "vision_timeline_events",
        ["vision_inspection_id"],
        unique=False,
    )
    op.create_index("ix_vision_timeline_events_occurred_at", "vision_timeline_events", ["occurred_at"], unique=False)

    # ── Digital twin persistence tables ───────────────────────────────────
    op.create_table(
        "twin_timeline_events",
        sa.Column("id", _uuid(), nullable=False),
        sa.Column("tower_id", _uuid(), sa.ForeignKey("towers.id"), nullable=False),
        sa.Column("event_type", sa.String(50), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("severity", sa.String(20), nullable=True),
        sa.Column("actor", sa.String(100), nullable=True),
        sa.Column("details", sa.JSON(), nullable=True),
        sa.Column("related_entity_id", sa.String(100), nullable=True),
        sa.Column("related_entity_type", sa.String(50), nullable=True),
        sa.Column("twin_version", sa.Integer(), nullable=True),
        sa.Column("event_timestamp", sa.DateTime(timezone=True), nullable=False),
        * _timestamp_cols(),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_twin_timeline_events_tower_id", "twin_timeline_events", ["tower_id"], unique=False)
    op.create_index("ix_twin_timeline_events_event_type", "twin_timeline_events", ["event_type"], unique=False)
    op.create_index(
        "ix_twin_timeline_events_event_timestamp", "twin_timeline_events", ["event_timestamp"], unique=False
    )

    op.create_table(
        "twin_sync_logs",
        sa.Column("id", _uuid(), nullable=False),
        sa.Column("tower_id", _uuid(), sa.ForeignKey("towers.id"), nullable=False),
        sa.Column("trigger_event", sa.String(50), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="completed"),
        sa.Column("health_score_before", sa.Float(), nullable=True),
        sa.Column("health_score_after", sa.Float(), nullable=True),
        sa.Column("risk_score_before", sa.Float(), nullable=True),
        sa.Column("risk_score_after", sa.Float(), nullable=True),
        sa.Column("version_before", sa.Integer(), nullable=True),
        sa.Column("version_after", sa.Integer(), nullable=True),
        sa.Column("defect_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("events_emitted", sa.JSON(), nullable=True),
        sa.Column("created_by_agent", sa.String(100), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("duration_ms", sa.Float(), nullable=True),
        * _timestamp_cols(),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_twin_sync_logs_tower_id", "twin_sync_logs", ["tower_id"], unique=False)

    op.create_table(
        "twin_health_records",
        sa.Column("id", _uuid(), nullable=False),
        sa.Column("tower_id", _uuid(), sa.ForeignKey("towers.id"), nullable=False),
        sa.Column("overall_score", sa.Float(), nullable=False),
        sa.Column("overall_status", sa.String(20), nullable=False),
        sa.Column("structural_score", sa.Float(), nullable=True),
        sa.Column("electrical_score", sa.Float(), nullable=True),
        sa.Column("mechanical_score", sa.Float(), nullable=True),
        sa.Column("environmental_score", sa.Float(), nullable=True),
        sa.Column("communication_score", sa.Float(), nullable=True),
        sa.Column("risk_score", sa.Float(), nullable=True),
        sa.Column("risk_level", sa.String(20), nullable=True),
        sa.Column("active_defect_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("twin_version", sa.Integer(), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        * _timestamp_cols(),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_twin_health_records_tower_id", "twin_health_records", ["tower_id"], unique=False)
    op.create_index(
        "ix_twin_health_records_recorded_at", "twin_health_records", ["recorded_at"], unique=False
    )

    # ── Prediction history tables (model-derived names; 0002 used singular) ─
    op.create_table(
        "prediction_historys",
        sa.Column("id", _uuid(), nullable=False),
        sa.Column("tower_id", _uuid(), sa.ForeignKey("towers.id"), nullable=False),
        sa.Column("component", sa.String(100), nullable=False),
        sa.Column("prediction_type", sa.String(30), nullable=False),
        sa.Column("predicted_value", sa.Numeric(12, 4), nullable=True),
        sa.Column("actual_value", sa.Numeric(12, 4), nullable=True),
        sa.Column("confidence_score", sa.Numeric(5, 4), nullable=True),
        sa.Column("model_version", sa.String(50), nullable=True),
        sa.Column("predictor_name", sa.String(50), nullable=True),
        sa.Column("input_features_hash", sa.String(64), nullable=True),
        sa.Column("input_snapshot", sa.JSON(), nullable=True),
        sa.Column("details", sa.JSON(), nullable=True),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        * _timestamp_cols(),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_prediction_historys_tower_id", "prediction_historys", ["tower_id"], unique=False)
    op.create_index(
        "ix_prediction_historys_prediction_type", "prediction_historys", ["prediction_type"], unique=False
    )
    op.create_index("ix_prediction_historys_generated_at", "prediction_historys", ["generated_at"], unique=False)

    op.create_table(
        "forecast_historys",
        sa.Column("id", _uuid(), nullable=False),
        sa.Column("tower_id", _uuid(), sa.ForeignKey("towers.id"), nullable=False),
        sa.Column("forecast_type", sa.String(20), nullable=False),
        sa.Column("interval_days", sa.Integer(), nullable=False),
        sa.Column("predicted_value", sa.Numeric(6, 2), nullable=False),
        sa.Column("confidence_score", sa.Numeric(5, 4), nullable=True),
        sa.Column("key_drivers", sa.JSON(), nullable=True),
        sa.Column("forecast_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        * _timestamp_cols(),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_forecast_historys_tower_id", "forecast_historys", ["tower_id"], unique=False)
    op.create_index("ix_forecast_historys_generated_at", "forecast_historys", ["generated_at"], unique=False)

    op.create_table(
        "recommendation_historys",
        sa.Column("id", _uuid(), nullable=False),
        sa.Column("tower_id", _uuid(), sa.ForeignKey("towers.id"), nullable=False),
        sa.Column("component", sa.String(100), nullable=False),
        sa.Column("priority", sa.String(20), nullable=False),
        sa.Column("recommendation_text", sa.Text(), nullable=False),
        sa.Column("recommended_action", sa.String(200), nullable=False),
        sa.Column("window_start", sa.DateTime(timezone=True), nullable=True),
        sa.Column("window_end", sa.DateTime(timezone=True), nullable=True),
        sa.Column("estimated_duration_hours", sa.Numeric(6, 1), nullable=True),
        sa.Column("required_skills", sa.JSON(), nullable=True),
        sa.Column("replacement_parts", sa.JSON(), nullable=True),
        sa.Column("reasoning", sa.Text(), nullable=True),
        sa.Column("is_executed", sa.Boolean(), nullable=True),
        sa.Column("executed_at", sa.DateTime(timezone=True), nullable=True),
        * _timestamp_cols(),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_recommendation_historys_tower_id", "recommendation_historys", ["tower_id"], unique=False
    )

    op.create_table(
        "risk_historys",
        sa.Column("id", _uuid(), nullable=False),
        sa.Column("tower_id", _uuid(), sa.ForeignKey("towers.id"), nullable=False),
        sa.Column("risk_score", sa.Numeric(6, 2), nullable=False),
        sa.Column("risk_level", sa.String(20), nullable=False),
        sa.Column("health_score", sa.Numeric(6, 2), nullable=True),
        sa.Column("defect_count", sa.Integer(), nullable=True),
        sa.Column("overdue_maintenance_count", sa.Integer(), nullable=True),
        sa.Column("contributing_factors", sa.JSON(), nullable=True),
        sa.Column("forecasted_risk_scores", sa.JSON(), nullable=True),
        sa.Column("model_version", sa.String(50), nullable=True),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        * _timestamp_cols(),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_risk_historys_tower_id", "risk_historys", ["tower_id"], unique=False)
    op.create_index("ix_risk_historys_generated_at", "risk_historys", ["generated_at"], unique=False)


def downgrade() -> None:
    for table in [
        "risk_historys",
        "recommendation_historys",
        "forecast_historys",
        "prediction_historys",
        "twin_health_records",
        "twin_sync_logs",
        "twin_timeline_events",
        "vision_timeline_events",
        "vision_queue_items",
        "vision_annotated_images",
        "vision_detections",
        "vision_inspections",
        "camera_configs",
        "medias",
    ]:
        op.drop_table(table)

    op.drop_column("users", "locked_until")
    op.drop_column("users", "failed_login_attempts")
    op.drop_column("users", "mfa_secret")
    op.drop_column("users", "mfa_enabled")
    op.drop_column("users", "is_email_verified")
    op.drop_column("users", "password_hash")
