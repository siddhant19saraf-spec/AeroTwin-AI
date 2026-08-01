"""Add Observability tables — logs, spans, alerts, incidents, system metrics.

Revision ID: 0008
Revises: 0007
Create Date: 2026-07-31
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0008"
down_revision: str | None = "0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _uuid_fk() -> sa.UUID:
    return sa.dialects.postgresql.UUID(as_uuid=True)


def upgrade() -> None:
    op.create_table(
        "ops_logs",
        sa.Column("id", _uuid_fk(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("level", sa.String(20), nullable=False),
        sa.Column("logger_name", sa.String(200), nullable=True),
        sa.Column("category", sa.String(30), nullable=False, server_default="system"),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("request_id", sa.String(64), nullable=True),
        sa.Column("trace_id", sa.String(64), nullable=True),
        sa.Column("method", sa.String(10), nullable=True),
        sa.Column("path", sa.String(300), nullable=True),
        sa.Column("status_code", sa.Integer(), nullable=True),
        sa.Column("duration_ms", sa.Float(), nullable=True),
        sa.Column("user_id", sa.String(64), nullable=True),
        sa.Column("agent", sa.String(120), nullable=True),
        sa.Column("source", sa.String(200), nullable=True),
        sa.Column("data", sa.JSON(), nullable=False, server_default=sa.text("'{}'::json")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ops_logs_timestamp", "ops_logs", ["timestamp"])
    op.create_index("ix_ops_logs_level", "ops_logs", ["level"])
    op.create_index("ix_ops_logs_category", "ops_logs", ["category"])
    op.create_index("ix_ops_logs_request_id", "ops_logs", ["request_id"])
    op.create_index("ix_ops_logs_trace_id", "ops_logs", ["trace_id"])

    op.create_table(
        "ops_spans",
        sa.Column("id", _uuid_fk(), nullable=False),
        sa.Column("trace_id", sa.String(64), nullable=False),
        sa.Column("parent_span_id", sa.String(64), nullable=True),
        sa.Column("span_id", sa.String(64), nullable=False),
        sa.Column("name", sa.String(300), nullable=False),
        sa.Column("kind", sa.String(30), nullable=False, server_default="internal"),
        sa.Column("service", sa.String(120), nullable=False, server_default="aerotwin-api"),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("duration_ms", sa.Float(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(20), nullable=False, server_default="ok"),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("attributes", sa.JSON(), nullable=False, server_default=sa.text("'{}'::json")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ops_spans_trace_id", "ops_spans", ["trace_id"])
    op.create_index("ix_ops_spans_parent_span_id", "ops_spans", ["parent_span_id"])
    op.create_index("uq_ops_spans_span_id", "ops_spans", ["span_id"], unique=True)

    op.create_table(
        "ops_alert_rules",
        sa.Column("id", _uuid_fk(), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("metric", sa.String(200), nullable=False),
        sa.Column("condition", sa.String(10), nullable=False, server_default="gt"),
        sa.Column("threshold", sa.Float(), nullable=False),
        sa.Column("severity", sa.String(20), nullable=False, server_default="warning"),
        sa.Column("cooldown_seconds", sa.Integer(), nullable=False, server_default="300"),
        sa.Column("source", sa.String(200), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ops_alert_rules_metric", "ops_alert_rules", ["metric"])
    op.create_unique_constraint("uq_ops_alert_rules_name", "ops_alert_rules", ["name"])

    op.create_table(
        "ops_incidents",
        sa.Column("id", _uuid_fk(), nullable=False),
        sa.Column("title", sa.String(300), nullable=False),
        sa.Column("severity", sa.String(20), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="open"),
        sa.Column("source", sa.String(200), nullable=True),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resolution", sa.Text(), nullable=True),
        sa.Column("meta", sa.JSON(), nullable=False, server_default=sa.text("'{}'::json")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ops_incidents_severity", "ops_incidents", ["severity"])
    op.create_index("ix_ops_incidents_status", "ops_incidents", ["status"])

    op.create_table(
        "ops_incident_timeline",
        sa.Column("id", _uuid_fk(), nullable=False),
        sa.Column("incident_id", _uuid_fk(), nullable=False),
        sa.Column("event_type", sa.String(50), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("severity", sa.String(20), nullable=True),
        sa.Column("actor", sa.String(120), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("data", sa.JSON(), nullable=False, server_default=sa.text("'{}'::json")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["incident_id"], ["ops_incidents.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ops_incident_timeline_incident_id", "ops_incident_timeline", ["incident_id"])

    op.create_table(
        "ops_alerts",
        sa.Column("id", _uuid_fk(), nullable=False),
        sa.Column("rule_name", sa.String(120), nullable=False),
        sa.Column("severity", sa.String(20), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="firing"),
        sa.Column("title", sa.String(300), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("source", sa.String(200), nullable=True),
        sa.Column("metric_value", sa.Float(), nullable=True),
        sa.Column("threshold", sa.Float(), nullable=True),
        sa.Column("first_fired_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_fired_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("acknowledged_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("acknowledged_by", sa.String(120), nullable=True),
        sa.Column("incident_id", _uuid_fk(), nullable=True),
        sa.Column("meta", sa.JSON(), nullable=False, server_default=sa.text("'{}'::json")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["incident_id"], ["ops_incidents.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ops_alerts_rule_name", "ops_alerts", ["rule_name"])
    op.create_index("ix_ops_alerts_severity", "ops_alerts", ["severity"])
    op.create_index("ix_ops_alerts_status", "ops_alerts", ["status"])

    op.create_table(
        "ops_system_metrics",
        sa.Column("id", _uuid_fk(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("metric_name", sa.String(120), nullable=False),
        sa.Column("value", sa.Float(), nullable=False),
        sa.Column("unit", sa.String(20), nullable=True),
        sa.Column("tags", sa.JSON(), nullable=False, server_default=sa.text("'{}'::json")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ops_system_metrics_timestamp", "ops_system_metrics", ["timestamp"])
    op.create_index("ix_ops_system_metrics_metric_name", "ops_system_metrics", ["metric_name"])


def downgrade() -> None:
    op.drop_table("ops_system_metrics")
    op.drop_table("ops_alerts")
    op.drop_table("ops_incident_timeline")
    op.drop_table("ops_incidents")
    op.drop_table("ops_alert_rules")
    op.drop_table("ops_spans")
    op.drop_table("ops_logs")
