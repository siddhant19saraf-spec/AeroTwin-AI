"""Hyperscale performance — telemetry indexes + drone status/connection tables.

Phase D15: Enterprise optimization.
- Adds the composite (drone_id, recorded_at) / (mission_id, recorded_at)
  indexes that telemetry time-range queries and retention pruning need.
- Adds the missing recorded_at index declared on the TelemetryRecord model
  (migration/model drift from 0003).
- Materializes the drone_status_records and connection_history tables
  (models exist since Phase 10 but were never migrated).

Revision ID: 0009
Revises: 0008
Create Date: 2026-08-01
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0009"
down_revision: str | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _uuid_fk() -> sa.UUID:
    return sa.dialects.postgresql.UUID(as_uuid=True)


def upgrade() -> None:
    # ── Telemetry hot-path indexes ────────────────────────────────────────
    op.create_index(
        "ix_telemetry_records_drone_id_recorded_at",
        "telemetry_records",
        ["drone_id", "recorded_at"],
        unique=False,
    )
    op.create_index(
        "ix_telemetry_records_mission_id_recorded_at",
        "telemetry_records",
        ["mission_id", "recorded_at"],
        unique=False,
    )
    op.create_index(
        "ix_telemetry_records_recorded_at",
        "telemetry_records",
        ["recorded_at"],
        unique=False,
    )

    # ── Drone status snapshots (dashboard / fleet health) ─────────────────
    op.create_table(
        "drone_status_records",
        sa.Column("id", _uuid_fk(), nullable=False),
        sa.Column("drone_id", sa.String(100), nullable=False),
        sa.Column("connection_state", sa.String(20), nullable=False, server_default="disconnected"),
        sa.Column("battery_percent", sa.Float(), nullable=False, server_default="0"),
        sa.Column("gps_fix", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("satellite_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("flight_mode", sa.String(50), nullable=False, server_default=""),
        sa.Column("armed", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("signal_strength", sa.Float(), nullable=False, server_default="0"),
        sa.Column("connection_quality", sa.Float(), nullable=False, server_default="0"),
        sa.Column("packet_loss_percent", sa.Float(), nullable=False, server_default="0"),
        sa.Column("telemetry_rate_hz", sa.Float(), nullable=False, server_default="0"),
        sa.Column("latency_ms", sa.Float(), nullable=False, server_default="0"),
        sa.Column("warnings", sa.JSON(), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_drone_status_records_drone_id", "drone_status_records", ["drone_id"], unique=False)
    op.create_index("ix_drone_status_records_recorded_at", "drone_status_records", ["recorded_at"], unique=False)
    op.create_index(
        "ix_drone_status_records_drone_id_recorded_at",
        "drone_status_records",
        ["drone_id", "recorded_at"],
        unique=False,
    )

    # ── Drone connection audit trail ──────────────────────────────────────
    op.create_table(
        "connection_historys",
        sa.Column("id", _uuid_fk(), nullable=False),
        sa.Column("drone_id", sa.String(100), nullable=False),
        sa.Column("event_type", sa.String(50), nullable=False),
        sa.Column("details", sa.JSON(), nullable=True),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_connection_historys_drone_id", "connection_historys", ["drone_id"], unique=False)
    op.create_index("ix_connection_historys_event_type", "connection_historys", ["event_type"], unique=False)
    op.create_index("ix_connection_historys_occurred_at", "connection_historys", ["occurred_at"], unique=False)


def downgrade() -> None:
    op.drop_table("connection_historys")
    op.drop_table("drone_status_records")
    op.drop_index("ix_telemetry_records_recorded_at", table_name="telemetry_records")
    op.drop_index("ix_telemetry_records_mission_id_recorded_at", table_name="telemetry_records")
    op.drop_index("ix_telemetry_records_drone_id_recorded_at", table_name="telemetry_records")
