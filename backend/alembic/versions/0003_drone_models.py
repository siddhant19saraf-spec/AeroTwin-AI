"""Add drone, telemetry, flight_log, and drone_image tables.

Revision ID: 0003
Revises: 0002_prediction_history
Create Date: 2026-07-26
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # ── Drones ─────────────────────────────────────────────────────
    op.create_table(
        "drones",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("drone_type", sa.String(50), nullable=False),
        sa.Column("autopilot", sa.String(50), nullable=False, server_default="px4"),
        sa.Column("connection_string", sa.String(500), nullable=True),
        sa.Column("uuid", sa.String(100), nullable=True, unique=True),
        sa.Column("model", sa.String(255), nullable=True),
        sa.Column("firmware_version", sa.String(50), nullable=True),
        sa.Column("is_simulated", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("is_connected", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("last_heartbeat_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("metadata_json", postgresql.JSON, nullable=True),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_foreign_key("fk_drones_created_by", "drones", "users", ["created_by"], ["id"])

    # ── Telemetry Records ──────────────────────────────────────────
    op.create_table(
        "telemetry_records",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("drone_id", postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("mission_id", postgresql.UUID(as_uuid=True), nullable=True, index=True),
        sa.Column("latitude", sa.Float, nullable=False, server_default="0.0"),
        sa.Column("longitude", sa.Float, nullable=False, server_default="0.0"),
        sa.Column("absolute_altitude", sa.Float, nullable=False, server_default="0.0"),
        sa.Column("relative_altitude", sa.Float, nullable=False, server_default="0.0"),
        sa.Column("ground_speed", sa.Float, nullable=False, server_default="0.0"),
        sa.Column("air_speed", sa.Float, nullable=False, server_default="0.0"),
        sa.Column("heading", sa.Float, nullable=False, server_default="0.0"),
        sa.Column("battery_percent", sa.Float, nullable=False, server_default="0.0"),
        sa.Column("battery_voltage", sa.Float, nullable=False, server_default="0.0"),
        sa.Column("flight_mode", sa.String(50), nullable=False, server_default=""),
        sa.Column("armed", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("gps_fix", sa.Integer, nullable=False, server_default="0"),
        sa.Column("satellite_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("signal_strength", sa.Float, nullable=False, server_default="0.0"),
        sa.Column("mission_progress", sa.Float, nullable=False, server_default="0.0"),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_foreign_key("fk_telemetry_drone", "telemetry_records", "drones", ["drone_id"], ["id"])
    op.create_foreign_key("fk_telemetry_mission", "telemetry_records", "missions", ["mission_id"], ["id"])

    # ── Flight Logs ────────────────────────────────────────────────
    op.create_table(
        "flight_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("drone_id", postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("mission_id", postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("waypoints_executed", sa.Integer, nullable=False, server_default="0"),
        sa.Column("total_waypoints", sa.Integer, nullable=False, server_default="0"),
        sa.Column("distance_flown_m", sa.Float, nullable=False, server_default="0.0"),
        sa.Column("max_altitude_m", sa.Float, nullable=False, server_default="0.0"),
        sa.Column("avg_speed_m_s", sa.Float, nullable=False, server_default="0.0"),
        sa.Column("battery_start", sa.Float, nullable=False, server_default="0.0"),
        sa.Column("battery_end", sa.Float, nullable=False, server_default="0.0"),
        sa.Column("errors", postgresql.JSON, nullable=True),
        sa.Column("log_data", postgresql.JSON, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_foreign_key("fk_flight_log_drone", "flight_logs", "drones", ["drone_id"], ["id"])
    op.create_foreign_key("fk_flight_log_mission", "flight_logs", "missions", ["mission_id"], ["id"])

    # ── Drone Images ───────────────────────────────────────────────
    op.create_table(
        "drone_images",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("mission_id", postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("drone_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("file_path", sa.String(1000), nullable=False),
        sa.Column("thumbnail_path", sa.String(1000), nullable=True),
        sa.Column("latitude", sa.Float, nullable=False, server_default="0.0"),
        sa.Column("longitude", sa.Float, nullable=False, server_default="0.0"),
        sa.Column("altitude", sa.Float, nullable=False, server_default="0.0"),
        sa.Column("heading", sa.Float, nullable=False, server_default="0.0"),
        sa.Column("file_size_bytes", sa.Integer, nullable=False, server_default="0"),
        sa.Column("triggered_by", sa.String(50), nullable=False, server_default="manual"),
        sa.Column("waypoint_index", sa.Integer, nullable=False, server_default="0"),
        sa.Column("defect_label", sa.String(255), nullable=True),
        sa.Column("confidence_score", sa.Float, nullable=True),
        sa.Column("ai_processed", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("ai_processed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_foreign_key("fk_drone_images_mission", "drone_images", "missions", ["mission_id"], ["id"])
    op.create_foreign_key("fk_drone_images_drone", "drone_images", "drones", ["drone_id"], ["id"])


def downgrade() -> None:
    op.drop_table("drone_images")
    op.drop_table("flight_logs")
    op.drop_table("telemetry_records")
    op.drop_table("drones")
