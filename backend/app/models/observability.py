"""Observability ORM models — logs, spans, alerts, incidents, system metrics.

Phase D14: Enterprise Observability & Site Reliability Engineering.

Tables:
- ops_logs: centralized structured log records (mission, drone, ai, auth,
  database, deployment, system, security, api categories).
- ops_spans: distributed tracing spans (http, db.query, agent, mission,
  workflow); grouped by trace_id into trees.
- ops_alert_rules: alert engine rules (metric + condition + threshold).
- ops_alerts: fired alerts (firing / acknowledged / resolved).
- ops_incidents: incidents auto-opened from firing alerts, closed on recovery.
- ops_incident_timeline: timeline entries per incident.
- ops_system_metrics: persisted system metric snapshots (cpu, memory, disk,
  network, gpu) for historical charts.
"""

from datetime import datetime
from uuid import UUID as PyUUID

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDMixin


class OpsLogRecord(Base, UUIDMixin, TimestampMixin):
    """A centralized structured log record."""

    __tablename__ = "ops_logs"

    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    level: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    logger_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    category: Mapped[str] = mapped_column(
        String(30), nullable=False, default="system", index=True,
        comment="mission | drone | ai | auth | database | deployment | system | security | api",
    )
    message: Mapped[str] = mapped_column(Text, nullable=False)
    request_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    trace_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    method: Mapped[str | None] = mapped_column(String(10), nullable=True)
    path: Mapped[str | None] = mapped_column(String(300), nullable=True)
    status_code: Mapped[int | None] = mapped_column(Integer, nullable=True)
    duration_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    user_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    agent: Mapped[str | None] = mapped_column(String(120), nullable=True)
    source: Mapped[str | None] = mapped_column(String(200), nullable=True)
    data: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)


class OpsSpan(Base, UUIDMixin, TimestampMixin):
    """A distributed tracing span."""

    __tablename__ = "ops_spans"

    trace_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    parent_span_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    span_id: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(300), nullable=False)
    kind: Mapped[str] = mapped_column(
        String(30), nullable=False, default="internal",
        comment="http | db.query | agent | mission | workflow | internal",
    )
    service: Mapped[str] = mapped_column(String(120), nullable=False, default="aerotwin-api")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    duration_ms: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ok")
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    attributes: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)


class OpsAlertRule(Base, UUIDMixin, TimestampMixin):
    """An alert engine rule (metric + condition + threshold + severity)."""

    __tablename__ = "ops_alert_rules"

    name: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    metric: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    condition: Mapped[str] = mapped_column(
        String(10), nullable=False, default="gt",
        comment="gt | gte | lt | lte | eq | ne",
    )
    threshold: Mapped[float] = mapped_column(Float, nullable=False)
    severity: Mapped[str] = mapped_column(
        String(20), nullable=False, default="warning",
        comment="critical | warning | info",
    )
    cooldown_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=300)
    source: Mapped[str | None] = mapped_column(String(200), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class OpsAlert(Base, UUIDMixin, TimestampMixin):
    """A fired alert."""

    __tablename__ = "ops_alerts"

    rule_name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="firing", index=True,
        comment="firing | acknowledged | resolved",
    )
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str | None] = mapped_column(String(200), nullable=True)
    metric_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    threshold: Mapped[float | None] = mapped_column(Float, nullable=True)
    first_fired_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_fired_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    acknowledged_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    incident_id: Mapped[PyUUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ops_incidents.id"), nullable=True
    )
    meta: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)


class OpsIncident(Base, UUIDMixin, TimestampMixin):
    """An incident, auto-opened from firing alerts and closed on recovery."""

    __tablename__ = "ops_incidents"

    title: Mapped[str] = mapped_column(String(300), nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="open", index=True,
        comment="open | investigating | resolved | closed",
    )
    source: Mapped[str | None] = mapped_column(String(200), nullable=True)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolution: Mapped[str | None] = mapped_column(Text, nullable=True)
    meta: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)


class OpsIncidentTimelineEntry(Base, UUIDMixin, TimestampMixin):
    """A timeline entry for an incident."""

    __tablename__ = "ops_incident_timeline"

    incident_id: Mapped[PyUUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ops_incidents.id"), nullable=False, index=True
    )
    event_type: Mapped[str] = mapped_column(
        String(50), nullable=False,
        comment="opened | alert.fired | escalated | investigation | recovery | resolved | closed | note",
    )
    message: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str | None] = mapped_column(String(20), nullable=True)
    actor: Mapped[str | None] = mapped_column(String(120), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    data: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)


class OpsSystemMetricSnapshot(Base, UUIDMixin, TimestampMixin):
    """A persisted system metric sample (one row per metric name per collection)."""

    __tablename__ = "ops_system_metrics"

    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    metric_name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str | None] = mapped_column(String(20), nullable=True)
    tags: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
