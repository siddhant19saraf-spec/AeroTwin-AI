"""Initial migration — create all application tables.

Revision ID: 0001
Revises:
Create Date: 2026-07-25
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # ── Users ──────────────────────────────────────────────────────
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("email", sa.String(255), unique=True, nullable=False, index=True),
        sa.Column("display_name", sa.String(255), nullable=False),
        sa.Column("role", sa.String(20), nullable=False, server_default="viewer"),
        sa.Column("region", sa.String(100), nullable=True),
        sa.Column("avatar_url", sa.String(500), nullable=True),
        sa.Column("preferences", postgresql.JSON, nullable=False, server_default="{}"),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default="true"),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    # ── Towers ─────────────────────────────────────────────────────
    op.create_table(
        "towers",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("tower_type", sa.String(50), nullable=False),
        sa.Column("latitude", sa.Numeric(10, 7), nullable=False),
        sa.Column("longitude", sa.Numeric(10, 7), nullable=False),
        sa.Column("height", sa.Numeric(8, 2), nullable=False),
        sa.Column("region", sa.String(100), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="active"),
        sa.Column("metadata", postgresql.JSON, nullable=False, server_default="{}"),
        sa.Column("twin_version", sa.Integer, nullable=False, server_default="0"),
        sa.Column("owner", sa.String(255), nullable=True),
        sa.Column("installed_at", sa.Date, nullable=True),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_towers_region", "towers", ["region"])
    op.create_index("ix_towers_status", "towers", ["status"])
    op.create_foreign_key("fk_towers_created_by", "towers", "users", ["created_by"], ["id"])

    # ── Missions ────────────────────────────────────────────────────
    op.create_table(
        "missions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("tower_id", postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("pilot_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="draft", index=True),
        sa.Column("waypoints", postgresql.JSON, nullable=False, server_default="[]"),
        sa.Column("flight_params", postgresql.JSON, nullable=False, server_default="{}"),
        sa.Column("drone_type", sa.String(100), nullable=True),
        sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_message", sa.Text, nullable=True),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_foreign_key("fk_missions_tower", "missions", "towers", ["tower_id"], ["id"])
    op.create_foreign_key("fk_missions_pilot", "missions", "users", ["pilot_id"], ["id"])
    op.create_foreign_key("fk_missions_created_by", "missions", "users", ["created_by"], ["id"])

    # ── Inspections ────────────────────────────────────────────────
    op.create_table(
        "inspections",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("mission_id", postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("tower_id", postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending", index=True),
        sa.Column("agent_summary", sa.Text, nullable=True),
        sa.Column("severity", sa.String(10), nullable=True),
        sa.Column("total_defects", sa.Integer, nullable=False, server_default="0"),
        sa.Column("human_reviewed", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("reviewed_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_foreign_key("fk_inspections_mission", "inspections", "missions", ["mission_id"], ["id"])
    op.create_foreign_key("fk_inspections_tower", "inspections", "towers", ["tower_id"], ["id"])
    op.create_foreign_key("fk_inspections_reviewer", "inspections", "users", ["reviewed_by"], ["id"])

    # ── Inspection Images ──────────────────────────────────────────
    op.create_table(
        "inspection_images",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("inspection_id", postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("gcs_path", sa.String(1024), nullable=False),
        sa.Column("thumbnail_path", sa.String(1024), nullable=True),
        sa.Column("original_filename", sa.String(500), nullable=True),
        sa.Column("file_size_bytes", sa.Integer, nullable=True),
        sa.Column("content_type", sa.String(100), nullable=True),
        sa.Column("checksum", sa.String(64), nullable=True),
        sa.Column("width", sa.Integer, nullable=True),
        sa.Column("height", sa.Integer, nullable=True),
        sa.Column("defect_label", sa.String(100), nullable=True),
        sa.Column("confidence_score", sa.Numeric(5, 4), nullable=True),
        sa.Column("bbox_coords", postgresql.JSON, nullable=True),
        sa.Column("is_annotated", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("annotated_gcs_path", sa.String(1024), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_foreign_key("fk_inspection_images_inspection", "inspection_images", "inspections", ["inspection_id"], ["id"])

    # ── Defects ────────────────────────────────────────────────────
    op.create_table(
        "defects",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("inspection_id", postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("tower_id", postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("image_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("component", sa.String(100), nullable=False),
        sa.Column("defect_type", sa.String(100), nullable=False),
        sa.Column("severity", sa.String(10), nullable=False, server_default="medium", index=True),
        sa.Column("confidence_score", sa.Numeric(5, 4), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("ai_metadata", postgresql.JSON, nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="open", index=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resolved_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_foreign_key("fk_defects_inspection", "defects", "inspections", ["inspection_id"], ["id"])
    op.create_foreign_key("fk_defects_tower", "defects", "towers", ["tower_id"], ["id"])
    op.create_foreign_key("fk_defects_image", "defects", "inspection_images", ["image_id"], ["id"])
    op.create_foreign_key("fk_defects_resolver", "defects", "users", ["resolved_by"], ["id"])

    # ── Digital Twin State ─────────────────────────────────────────
    op.create_table(
        "digital_twin_states",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("tower_id", postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("version", sa.Integer, nullable=False),
        sa.Column("snapshot", postgresql.JSON, nullable=False),
        sa.Column("delta", postgresql.JSON, nullable=True),
        sa.Column("health_score", sa.Numeric(5, 2), nullable=True),
        sa.Column("component_scores", postgresql.JSON, nullable=True),
        sa.Column("created_by_agent", sa.String(100), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
    )
    op.create_foreign_key("fk_digital_twin_tower", "digital_twin_states", "towers", ["tower_id"], ["id"])
    op.create_unique_constraint("uq_twin_tower_version", "digital_twin_states", ["tower_id", "version"])

    # ── Maintenance Predictions ────────────────────────────────────
    op.create_table(
        "maintenance_predictions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("tower_id", postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("component", sa.String(100), nullable=False),
        sa.Column("rul_days", sa.Integer, nullable=True),
        sa.Column("risk_score", sa.Numeric(5, 2), nullable=True),
        sa.Column("confidence", sa.Numeric(5, 4), nullable=True),
        sa.Column("next_recommended_date", sa.Date, nullable=True),
        sa.Column("model_version", sa.String(50), nullable=True),
        sa.Column("input_snapshot", postgresql.JSON, nullable=True),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False, index=True),
    )
    op.create_foreign_key("fk_maintenance_predictions_tower", "maintenance_predictions", "towers", ["tower_id"], ["id"])

    # ── Reports ────────────────────────────────────────────────────
    op.create_table(
        "reports",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("tower_id", postgresql.UUID(as_uuid=True), nullable=True, index=True),
        sa.Column("type", sa.String(20), nullable=False),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("gcs_path", sa.String(1024), nullable=False),
        sa.Column("preview_gcs_path", sa.String(1024), nullable=True),
        sa.Column("file_size_bytes", sa.Integer, nullable=True),
        sa.Column("page_count", sa.Integer, nullable=True),
        sa.Column("generated_by_agent", sa.String(100), nullable=True),
        sa.Column("metadata", postgresql.JSON, nullable=True),
        sa.Column("date_from", sa.Date, nullable=True),
        sa.Column("date_to", sa.Date, nullable=True),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False, index=True),
    )
    op.create_foreign_key("fk_reports_tower", "reports", "towers", ["tower_id"], ["id"])

    # ── Notifications ──────────────────────────────────────────────
    op.create_table(
        "notifications",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("type", sa.String(50), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("message", sa.Text, nullable=True),
        sa.Column("data", postgresql.JSON, nullable=True),
        sa.Column("is_read", sa.Boolean, nullable=False, server_default="false", index=True),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_foreign_key("fk_notifications_user", "notifications", "users", ["user_id"], ["id"])

    # ── Audit Logs ─────────────────────────────────────────────────
    op.create_table(
        "audit_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("action", sa.String(100), nullable=False, index=True),
        sa.Column("resource", sa.String(50), nullable=False),
        sa.Column("resource_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("old_values", postgresql.JSON, nullable=True),
        sa.Column("new_values", postgresql.JSON, nullable=True),
        sa.Column("ip_address", sa.String(45), nullable=True),
        sa.Column("user_agent", sa.Text, nullable=True),
        sa.Column("request_id", sa.String(100), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
    )
    op.create_foreign_key("fk_audit_logs_user", "audit_logs", "users", ["user_id"], ["id"])


def downgrade() -> None:
    """Drop all tables in reverse dependency order."""
    op.drop_table("audit_logs")
    op.drop_table("notifications")
    op.drop_table("reports")
    op.drop_table("maintenance_predictions")
    op.drop_table("digital_twin_states")
    op.drop_table("defects")
    op.drop_table("inspection_images")
    op.drop_table("inspections")
    op.drop_table("missions")
    op.drop_table("towers")
    op.drop_table("users")
