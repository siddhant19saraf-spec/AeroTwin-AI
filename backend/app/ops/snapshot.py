"""Ops snapshot service — aggregates live operational state for dashboards.

Phase D14: Enterprise Observability & SRE.

collect() merges: system metrics, component health, API latency/error
metrics (from the span store), WebSocket connection stats, queue depth,
mission success rate (DB), agent success rate, telemetry rate (DB), and
alert/incident counts. Everything is best-effort: an unavailable source
yields None rather than failing the snapshot.
"""

import time
from datetime import UTC, datetime, timedelta
from typing import Any

import structlog
from sqlalchemy import func, select

from app.models.drone import TelemetryRecord
from app.models.mission import Mission
from app.models.observability import OpsAlert, OpsIncident, OpsSystemMetricSnapshot
from app.models.prediction_history import PredictionHistory

logger = structlog.get_logger(__name__)


def _uptime_seconds() -> float:
    return time.monotonic()


class OpsSnapshotService:
    """Builds the live operational snapshot."""

    async def collect(self, session: Any) -> dict[str, Any]:
        health = await self.component_health()
        system = await self.system_metrics()
        api = self.api_metrics()
        ws = self.ws_stats()
        missions = await self.mission_stats(session)
        agents = await self.agent_stats(session)
        telemetry = await self.telemetry_rate(session)
        predictions = await self.inference_stats(session)
        alerts = await self.alert_counts(session)
        incidents = await self.incident_counts(session)
        queue = self.queue_depth()

        overall = health.get("status", "degraded")
        degraded_components = [
            name
            for name, check in health.get("checks", {}).items()
            if check.get("status") in ("degraded", "unhealthy")
        ]

        return {
            "collected_at": datetime.now(UTC),
            "uptime_seconds": round(_uptime_seconds(), 1),
            "overall_health": overall,
            "degraded_components": degraded_components,
            "system": system,
            "api": api,
            "websockets": ws,
            "queue_depth": queue,
            "missions": missions,
            "agents": agents,
            "telemetry_rate_per_min": telemetry,
            "inference": predictions,
            "alerts": alerts,
            "incidents": incidents,
            "components": health.get("checks", {}),
        }

    async def component_health(self) -> dict[str, Any]:
        from app.observability.health import get_health_registry

        try:
            return await get_health_registry().check_all()
        except Exception as exc:
            logger.debug("ops_health_failed", error=str(exc))
            return {"status": "degraded", "checks": {}}

    async def system_metrics(self) -> dict[str, Any]:
        from app.observability.system import get_system_metrics_sampler

        try:
            return await get_system_metrics_sampler().sample()
        except Exception as exc:
            logger.debug("ops_system_sample_failed", error=str(exc))
            return {}

    def api_metrics(self) -> dict[str, Any]:
        from app.observability.tracing import get_span_store

        try:
            return get_span_store().api_metrics(window_seconds=300)
        except Exception as exc:
            logger.debug("ops_api_metrics_failed", error=str(exc))
            return {}

    def ws_stats(self) -> dict[str, Any]:
        try:
            from app.realtime import get_ws_manager

            stats = get_ws_manager().get_stats()
            return {
                "connections": stats.get("active_connections", 0),
                "rooms": len(stats.get("active_rooms", [])),
                "total_connections": stats.get("total_connections", 0),
            }
        except Exception as exc:
            logger.debug("ops_ws_stats_failed", error=str(exc))
            return {}

    def queue_depth(self) -> int | None:
        try:
            from app.orchestration import get_workflow_orchestrator

            orchestrator = get_workflow_orchestrator()
            if orchestrator is None:
                return None
            return getattr(orchestrator, "queue_depth", lambda: 0)()
        except Exception as exc:
            logger.debug("ops_queue_depth_failed", error=str(exc))
            return None

    async def mission_stats(self, session: Any) -> dict[str, Any]:
        """Mission success rate over the last 24 hours from the mission table."""
        try:
            cutoff = datetime.now(UTC) - timedelta(hours=24)
            result = await session.execute(
                select(Mission.status, func.count()).where(Mission.started_at >= cutoff).group_by(Mission.status)
            )
            counts: dict[str, int] = {}
            for status, count in result.all():
                counts[status] = count
            completed = counts.get("completed", 0)
            failed = counts.get("failed", 0) + counts.get("aborted", 0)
            total = sum(counts.values())
            return {
                "total_24h": total,
                "completed": completed,
                "failed": failed,
                "success_rate": round(completed / total, 4) if total else None,
            }
        except Exception as exc:
            logger.debug("ops_mission_stats_failed", error=str(exc))
            return {}

    async def agent_stats(self, session: Any) -> dict[str, Any]:
        """Agent success rate from agent-kind spans over the last hour."""
        try:
            from app.observability.tracing import get_span_store

            store = get_span_store()
            spans = store.get_recent_traces(limit=500)
            agent_spans = [t for t in spans if t.get("kind") == "agent"]
            if not agent_spans:
                return {"total_1h": 0, "success_rate": None}
            errors = sum(1 for t in agent_spans if t.get("status") == "error")
            return {
                "total_1h": len(agent_spans),
                "failed": errors,
                "success_rate": round((len(agent_spans) - errors) / len(agent_spans), 4),
            }
        except Exception as exc:
            logger.debug("ops_agent_stats_failed", error=str(exc))
            return {}

    async def telemetry_rate(self, session: Any) -> int | None:
        """Telemetry packets persisted in the last 60 seconds."""
        try:
            cutoff = datetime.now(UTC) - timedelta(seconds=60)
            result = await session.execute(
                select(func.count()).select_from(TelemetryRecord).where(
                    TelemetryRecord.recorded_at >= cutoff
                )
            )
            return result.scalar() or 0
        except Exception as exc:
            logger.debug("ops_telemetry_rate_failed", error=str(exc))
            return None

    async def inference_stats(self, session: Any) -> dict[str, Any]:
        """Prediction activity over the last hour."""
        try:
            cutoff = datetime.now(UTC) - timedelta(hours=1)
            result = await session.execute(
                select(func.count()).select_from(PredictionHistory).where(
                    PredictionHistory.generated_at >= cutoff
                )
            )
            return {"predictions_1h": result.scalar() or 0}
        except Exception as exc:
            logger.debug("ops_inference_stats_failed", error=str(exc))
            return {}

    async def alert_counts(self, session: Any) -> dict[str, Any]:
        try:
            result = await session.execute(
                select(OpsAlert.severity, func.count())
                .where(OpsAlert.status == "firing")
                .group_by(OpsAlert.severity)
            )
            by_severity: dict[str, int] = {}
            total = 0
            for severity, count in result.all():
                by_severity[severity] = count
                total += count
            return {"firing_total": total, "by_severity": by_severity}
        except Exception as exc:
            logger.debug("ops_alert_counts_failed", error=str(exc))
            return {}

    async def incident_counts(self, session: Any) -> dict[str, Any]:
        try:
            result = await session.execute(
                select(OpsIncident.status, func.count())
                .where(OpsIncident.status.in_(("open", "investigating", "resolved")))
                .group_by(OpsIncident.status)
            )
            counts = {status: count for status, count in result.all()}
            return {
                "open": counts.get("open", 0) + counts.get("investigating", 0),
                "resolved_24h": 0,
                "total": sum(counts.values()),
            }
        except Exception as exc:
            logger.debug("ops_incident_counts_failed", error=str(exc))
            return {}

    async def system_metric_history(
        self, session: Any, *, minutes: int = 60
    ) -> list[dict[str, Any]]:
        """Recent persisted system metric snapshots for charts."""
        try:
            cutoff = datetime.now(UTC) - timedelta(minutes=minutes)
            result = await session.execute(
                select(OpsSystemMetricSnapshot)
                .where(OpsSystemMetricSnapshot.timestamp >= cutoff)
                .order_by(OpsSystemMetricSnapshot.timestamp)
            )
            return [
                {
                    "timestamp": row.timestamp,
                    "metric_name": row.metric_name,
                    "value": row.value,
                    "unit": row.unit,
                    "tags": row.tags,
                }
                for row in result.scalars().all()
            ]
        except Exception as exc:
            logger.debug("ops_metric_history_failed", error=str(exc))
            return []


_ops_snapshot_service: OpsSnapshotService | None = None


def get_ops_snapshot_service() -> OpsSnapshotService:
    global _ops_snapshot_service
    if _ops_snapshot_service is None:
        _ops_snapshot_service = OpsSnapshotService()
    return _ops_snapshot_service
