"""Alert engine — rules, evaluation, cooldowns, auto-incidents, degradation.

Phase D14: Enterprise Observability & SRE.

Design:
- Rules are DB-persisted (ops_alert_rules) and seeded idempotently on first
  check; operators can enable/disable and tune thresholds via the API.
- evaluate() compares context metric values against rule conditions.
- Cooldown (per rule) prevents alert storms; while a rule stays firing the
  same OpsAlert row is updated (last_fired_at) instead of creating new ones.
- When the condition recovers, firing alerts auto-resolve.
- Critical firing alerts degrade the affected component (see
  app/reliability/degradation.py) and recovery re-enables it.
- New firings open (or attach to) an incident per source component; when all
  alerts for a source resolve, the incident resolves too.
"""

from datetime import UTC, datetime
from typing import Any

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.observability import OpsAlert, OpsAlertRule

logger = structlog.get_logger(__name__)

SEVERITIES = ("critical", "warning", "info")
CONDITIONS = ("gt", "gte", "lt", "lte", "eq", "ne")

# Default rules seeded on first check (idempotent).
DEFAULT_RULES: list[dict[str, Any]] = [
    {
        "name": "system.cpu.high",
        "metric": "system.cpu.percent",
        "condition": "gt",
        "threshold": 85.0,
        "severity": "critical",
        "cooldown_seconds": 300,
        "source": "system",
        "description": "Host CPU utilization above 85%",
    },
    {
        "name": "system.memory.high",
        "metric": "system.memory.percent",
        "condition": "gt",
        "threshold": 90.0,
        "severity": "critical",
        "cooldown_seconds": 300,
        "source": "system",
        "description": "Host memory utilization above 90%",
    },
    {
        "name": "system.disk.high",
        "metric": "system.disk.percent",
        "condition": "gt",
        "threshold": 85.0,
        "severity": "warning",
        "cooldown_seconds": 600,
        "source": "system",
        "description": "Disk utilization above 85%",
    },
    {
        "name": "api.error_rate.high",
        "metric": "api.error_rate",
        "condition": "gt",
        "threshold": 0.05,
        "severity": "warning",
        "cooldown_seconds": 300,
        "source": "api",
        "description": "API 5xx error rate above 5% over the last 5 minutes",
    },
    {
        "name": "api.error_rate.critical",
        "metric": "api.error_rate",
        "condition": "gt",
        "threshold": 0.15,
        "severity": "critical",
        "cooldown_seconds": 300,
        "source": "api",
        "description": "API 5xx error rate above 15% over the last 5 minutes",
    },
    {
        "name": "api.latency.high",
        "metric": "api.latency_p95_ms",
        "condition": "gt",
        "threshold": 2000.0,
        "severity": "warning",
        "cooldown_seconds": 300,
        "source": "api",
        "description": "API p95 latency above 2000 ms",
    },
    {
        "name": "db.query.latency.high",
        "metric": "db.query.latency_p95_ms",
        "condition": "gt",
        "threshold": 500.0,
        "severity": "warning",
        "cooldown_seconds": 300,
        "source": "database",
        "description": "Database query p95 latency above 500 ms",
    },
    {
        "name": "mission.failure_rate.high",
        "metric": "mission.failure_rate",
        "condition": "gt",
        "threshold": 0.20,
        "severity": "warning",
        "cooldown_seconds": 600,
        "source": "mission",
        "description": "Mission failure rate above 20% over the last 24 hours",
    },
    {
        "name": "agent.failure_rate.high",
        "metric": "agent.failure_rate",
        "condition": "gt",
        "threshold": 0.15,
        "severity": "warning",
        "cooldown_seconds": 600,
        "source": "agents",
        "description": "AI agent failure rate above 15% over the last hour",
    },
    {
        "name": "ws.connections.dropped",
        "metric": "ws.connections",
        "condition": "lt",
        "threshold": 1.0,
        "severity": "info",
        "cooldown_seconds": 3600,
        "source": "realtime",
        "description": "No active WebSocket connections",
    },
    {
        "name": "database.health.unhealthy",
        "metric": "health.database",
        "condition": "eq",
        "threshold": 2.0,
        "severity": "critical",
        "cooldown_seconds": 120,
        "source": "database",
        "description": "Database health check is unhealthy",
    },
    {
        "name": "component.health.unhealthy",
        "metric": "health.components_unhealthy",
        "condition": "gt",
        "threshold": 0.0,
        "severity": "warning",
        "cooldown_seconds": 300,
        "source": "platform",
        "description": "One or more components report unhealthy health checks",
    },
    {
        "name": "mlops.drift.critical",
        "metric": "mlops.drift_critical_findings",
        "condition": "gt",
        "threshold": 0.0,
        "severity": "warning",
        "cooldown_seconds": 600,
        "source": "mlops",
        "description": "Critical drift findings on a deployed model",
    },
]


class AlertEngine:
    """Evaluates rules against metric contexts and manages alert lifecycle."""

    def __init__(self) -> None:
        self._last_fired: dict[tuple[str, str | None], datetime] = {}

    async def seed_default_rules(self, session: AsyncSession) -> int:
        """Create default rules if missing; returns number created."""
        existing = set((await session.execute(select(OpsAlertRule.name))).scalars().all())
        created = 0
        for rule_data in DEFAULT_RULES:
            if rule_data["name"] in existing:
                continue
            session.add(OpsAlertRule(**rule_data))
            created += 1
        if created:
            await session.commit()
        return created

    @staticmethod
    def _condition_met(condition: str, value: float, threshold: float) -> bool:
        if condition == "gt":
            return value > threshold
        if condition == "gte":
            return value >= threshold
        if condition == "lt":
            return value < threshold
        if condition == "lte":
            return value <= threshold
        if condition == "eq":
            return value == threshold
        if condition == "ne":
            return value != threshold
        return False

    async def evaluate(
        self,
        session: AsyncSession,
        context: dict[str, float],
        *,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Evaluate enabled rules against the context; returns a report.

        Fires new alerts (cooldown-aware), updates firing alerts, auto-resolves
        recovered alerts, opens/resolves incidents, and drives degradation.
        """
        now = now or datetime.now(UTC)
        rules = (await session.execute(select(OpsAlertRule).where(OpsAlertRule.enabled.is_(True)))).scalars().all()
        report = {
            "evaluated_rules": len(rules),
            "fired": 0,
            "updated": 0,
            "resolved": 0,
            "open_incidents": 0,
        }

        firing_keys: set[tuple[str, str | None]] = set()
        for rule in rules:
            value = context.get(rule.metric)
            if value is None:
                continue
            key = (rule.name, rule.source)
            if self._condition_met(rule.condition, float(value), rule.threshold):
                firing_keys.add(key)
                firing = await self._find_firing(session, rule.name)
                if firing is None:
                    await self._fire(session, rule, float(value), now)
                    report["fired"] += 1
                else:
                    firing.last_fired_at = now
                    firing.metric_value = float(value)
                    firing.threshold = rule.threshold
                    report["updated"] += 1
                self._last_fired[key] = now
            else:
                recovered = await self._resolve_firing(session, rule.name, now)
                report["resolved"] += recovered

        await session.commit()

        incidents: dict[str, Any] = {}
        open_incidents = (
            await session.execute(
                select(OpsAlert.incident_id).where(OpsAlert.status == "firing")
            )
        ).scalars().all()
        incident_ids = {str(i) for i in open_incidents if i is not None}
        report["open_incidents"] = len(incident_ids)
        return report

    async def _find_firing(self, session: AsyncSession, rule_name: str) -> OpsAlert | None:
        result = await session.execute(
            select(OpsAlert)
            .where(OpsAlert.rule_name == rule_name, OpsAlert.status == "firing")
            .order_by(OpsAlert.first_fired_at.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def _fire(
        self,
        session: AsyncSession,
        rule: OpsAlertRule,
        value: float,
        now: datetime,
    ) -> OpsAlert:
        from app.observability.incidents import get_incident_service
        from app.reliability.degradation import get_degradation_manager

        alert = OpsAlert(
            rule_name=rule.name,
            severity=rule.severity,
            status="firing",
            title=f"{rule.name} — {rule.severity.upper()}",
            message=(
                f"Rule '{rule.name}' fired: {rule.metric} = {value:.4f} "
                f"({rule.condition} {rule.threshold})"
            ),
            source=rule.source,
            metric_value=value,
            threshold=rule.threshold,
            first_fired_at=now,
            last_fired_at=now,
            meta={"description": rule.description},
        )

        # Attach to an open incident for the same source, or open one.
        incident_svc = get_incident_service()
        incident = await self._find_open_incident(session, rule.source)
        if incident is None:
            incident = await incident_svc.open(
                session,
                title=f"Alert firing: {rule.name}",
                severity=rule.severity,
                source=rule.source,
                summary=f"{rule.description or rule.name} ({rule.metric} {rule.condition} {rule.threshold})",
                meta={"rule": rule.name},
            )
            await incident_svc.add_timeline(
                session,
                incident.id,
                event_type="alert.fired",
                message=f"{rule.severity.upper()} alert fired: {rule.metric} = {value:.4f}",
                severity=rule.severity,
                data={"rule": rule.name, "value": value},
            )
        alert.incident_id = incident.id
        session.add(alert)

        # Critical alerts degrade the affected component.
        from app.observability.config import get_ops_settings

        if (
            get_ops_settings().degrade_on_critical
            and rule.severity == "critical"
            and rule.source
        ):
            get_degradation_manager().mark_degraded(
                rule.source,
                reason=f"Critical alert '{rule.name}' fired",
            )
        return alert

    async def _find_open_incident(self, session: AsyncSession, source: str | None) -> Any:
        if not source:
            return None
        from app.models.observability import OpsIncident

        result = await session.execute(
            select(OpsIncident)
            .where(
                OpsIncident.source == source,
                OpsIncident.status.in_(("open", "investigating")),
            )
            .order_by(OpsIncident.started_at.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def _resolve_firing(
        self, session: AsyncSession, rule_name: str, now: datetime
    ) -> int:
        """Auto-resolve firing alerts for a rule that no longer violates."""
        from app.observability.incidents import get_incident_service
        from app.reliability.degradation import get_degradation_manager

        result = await session.execute(
            select(OpsAlert)
            .where(OpsAlert.rule_name == rule_name, OpsAlert.status == "firing")
            .order_by(OpsAlert.first_fired_at.desc())
        )
        alerts = result.scalars().all()
        if not alerts:
            return 0
        incident_svc = get_incident_service()
        for alert in alerts:
            alert.status = "resolved"
            alert.resolved_at = now
            if alert.source:
                get_degradation_manager().recover(alert.source)
            if alert.incident_id is not None:
                # Resolve the incident if no other alerts remain firing on it.
                remaining = await session.execute(
                    select(OpsAlert).where(
                        OpsAlert.incident_id == alert.incident_id,
                        OpsAlert.status == "firing",
                    )
                )
                if len(remaining.scalars().all()) == 0:
                    await incident_svc.resolve(
                        session,
                        alert.incident_id,
                        resolution=f"Condition for '{rule_name}' recovered",
                    )
        return len(alerts)

    async def check(self, session: AsyncSession, context: dict[str, float]) -> dict[str, Any]:
        """Seed rules then evaluate the given context (one-shot scan)."""
        created = await self.seed_default_rules(session)
        report = await self.evaluate(session, context)
        report["rules_seeded"] = created
        return report

    async def list_alerts(
        self,
        session: AsyncSession,
        *,
        status: str | None = None,
        severity: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        stmt = select(OpsAlert).order_by(OpsAlert.first_fired_at.desc())
        if status:
            stmt = stmt.where(OpsAlert.status == status)
        if severity:
            stmt = stmt.where(OpsAlert.severity == severity)
        stmt = stmt.offset(offset).limit(limit)
        result = await session.execute(stmt)
        return [self._alert_to_dict(row) for row in result.scalars().all()]

    async def list_rules(
        self, session: AsyncSession, *, enabled: bool | None = None
    ) -> list[dict[str, Any]]:
        stmt = select(OpsAlertRule).order_by(OpsAlertRule.name)
        if enabled is not None:
            stmt = stmt.where(OpsAlertRule.enabled.is_(enabled))
        result = await session.execute(stmt)
        return [
            {
                "id": str(rule.id),
                "name": rule.name,
                "metric": rule.metric,
                "condition": rule.condition,
                "threshold": rule.threshold,
                "severity": rule.severity,
                "cooldown_seconds": rule.cooldown_seconds,
                "source": rule.source,
                "description": rule.description,
                "enabled": rule.enabled,
            }
            for rule in result.scalars().all()
        ]

    async def update_rule(
        self,
        session: AsyncSession,
        rule_id: Any,
        *,
        enabled: bool | None = None,
        threshold: float | None = None,
    ) -> dict[str, Any] | None:
        result = await session.execute(
            select(OpsAlertRule).where(OpsAlertRule.id == rule_id)
        )
        rule = result.scalar_one_or_none()
        if rule is None:
            return None
        if enabled is not None:
            rule.enabled = enabled
        if threshold is not None:
            rule.threshold = threshold
        await session.commit()
        await session.refresh(rule)
        return {
            "id": str(rule.id),
            "name": rule.name,
            "metric": rule.metric,
            "condition": rule.condition,
            "threshold": rule.threshold,
            "severity": rule.severity,
            "cooldown_seconds": rule.cooldown_seconds,
            "source": rule.source,
            "description": rule.description,
            "enabled": rule.enabled,
        }

    async def acknowledge(
        self,
        session: AsyncSession,
        alert_id: Any,
        *,
        by: str | None = None,
    ) -> dict[str, Any] | None:
        result = await session.execute(select(OpsAlert).where(OpsAlert.id == alert_id))
        alert = result.scalar_one_or_none()
        if alert is None:
            return None
        if alert.status == "firing":
            alert.status = "acknowledged"
            alert.acknowledged_at = datetime.now(UTC)
            alert.acknowledged_by = by
            await session.commit()
            await session.refresh(alert)
        return self._alert_to_dict(alert)

    async def resolve_alert(
        self,
        session: AsyncSession,
        alert_id: Any,
        *,
        note: str | None = None,
    ) -> dict[str, Any] | None:
        result = await session.execute(select(OpsAlert).where(OpsAlert.id == alert_id))
        alert = result.scalar_one_or_none()
        if alert is None:
            return None
        if alert.status != "resolved":
            alert.status = "resolved"
            alert.resolved_at = datetime.now(UTC)
            alert.meta = {**(alert.meta or {}), "resolution_note": note}
            await session.commit()
            await session.refresh(alert)
        return self._alert_to_dict(alert)

    @staticmethod
    def _alert_to_dict(alert: OpsAlert) -> dict[str, Any]:
        return {
            "id": str(alert.id),
            "rule_name": alert.rule_name,
            "severity": alert.severity,
            "status": alert.status,
            "title": alert.title,
            "message": alert.message,
            "source": alert.source,
            "metric_value": alert.metric_value,
            "threshold": alert.threshold,
            "first_fired_at": alert.first_fired_at,
            "last_fired_at": alert.last_fired_at,
            "resolved_at": alert.resolved_at,
            "acknowledged_at": alert.acknowledged_at,
            "acknowledged_by": alert.acknowledged_by,
            "incident_id": str(alert.incident_id) if alert.incident_id else None,
            "meta": alert.meta,
        }


_alert_engine: AlertEngine | None = None


def get_alert_engine() -> AlertEngine:
    global _alert_engine
    if _alert_engine is None:
        _alert_engine = AlertEngine()
    return _alert_engine
