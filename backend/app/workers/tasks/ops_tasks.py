"""Observability periodic Celery tasks (Phase D14).

Scheduled tasks for the SRE stack:
- task_collect_system_metrics: sample host metrics and persist snapshots.
- task_evaluate_alert_rules: auto-build the alert context and evaluate rules.
- task_check_component_health: run all health checks and feed the alert engine.
- task_prune_ops_data: enforce retention on logs, spans, and resolved alerts.
"""

import asyncio
import time
from datetime import UTC, datetime, timedelta

import structlog

from app.workers.celery_app import celery_app

logger = structlog.get_logger(__name__)


def _session():
    from app.database import async_session_factory

    return async_session_factory()


@celery_app.task(queue="default")
def task_collect_system_metrics() -> dict:
    """Sample CPU/memory/disk/network/GPU and persist system metric rows."""
    t0 = time.monotonic()

    async def _collect() -> dict:
        from app.observability.system import get_system_metrics_sampler

        sample = await get_system_metrics_sampler().sample()
        rows = []
        now = datetime.now(UTC)
        cpu = sample.get("cpu") or {}
        mem = sample.get("memory") or {}
        disk = sample.get("disk") or {}
        net = sample.get("network") or {}
        gpu = sample.get("gpu") or {}
        proc = sample.get("process") or {}
        metric_sources = [
            ("system.cpu.percent", cpu.get("percent"), "%"),
            ("system.memory.percent", mem.get("percent"), "%"),
            ("system.disk.percent", disk.get("percent"), "%"),
            ("system.network.bytes_sent_per_sec", net.get("bytes_sent_per_sec"), "B/s"),
            ("system.network.bytes_recv_per_sec", net.get("bytes_recv_per_sec"), "B/s"),
            ("system.gpu.utilization_percent", gpu.get("utilization_percent"), "%"),
            ("system.gpu.memory_used_mb", gpu.get("memory_used_mb"), "MB"),
            ("process.cpu_percent", proc.get("cpu_percent"), "%"),
            ("process.memory_rss_mb", proc.get("memory_rss_mb"), "MB"),
            ("process.threads", proc.get("threads"), ""),
        ]
        session = await _session()
        try:
            from sqlalchemy import insert

            from app.models.observability import OpsSystemMetricSnapshot

            for name, value, unit in metric_sources:
                if value is None:
                    continue
                await session.execute(
                    insert(OpsSystemMetricSnapshot).values(
                        timestamp=now,
                        metric_name=name,
                        value=float(value),
                        unit=unit,
                        tags={},
                    )
                )
            await session.commit()
        finally:
            await session.close()
        return {
            "metrics_persisted": sum(1 for _, v, _ in metric_sources if v is not None),
            "gpu_detected": gpu is not None,
        }

    try:
        result = asyncio.run(_collect())
        logger.info("ops_system_metrics_collected", **result, elapsed=round(time.monotonic() - t0, 2))
        return {"task": "collect_system_metrics", **result}
    except Exception as exc:
        logger.error("ops_system_metrics_failed", error=str(exc))
        return {"task": "collect_system_metrics", "error": str(exc)}


@celery_app.task(queue="default")
def task_evaluate_alert_rules() -> dict:
    """Build the alert context and run the alert engine scan."""
    t0 = time.monotonic()

    async def _evaluate() -> dict:
        from app.observability.alerts import get_alert_engine
        from app.ops.api import _build_alert_context

        session = await _session()
        try:
            engine = get_alert_engine()
            context = await _build_alert_context(session)
            report = await engine.check(session, context)
            await session.commit()
            return {"rules_evaluated": report.get("evaluated_rules", 0),
                    "fired": report.get("fired", 0),
                    "resolved": report.get("resolved", 0),
                    "open_incidents": report.get("open_incidents", 0)}
        finally:
            await session.close()

    try:
        result = asyncio.run(_evaluate())
        logger.info("ops_alert_rules_evaluated", **result, elapsed=round(time.monotonic() - t0, 2))
        return {"task": "evaluate_alert_rules", **result}
    except Exception as exc:
        logger.error("ops_alert_rules_failed", error=str(exc))
        return {"task": "evaluate_alert_rules", "error": str(exc)}


@celery_app.task(queue="default")
def task_check_component_health() -> dict:
    """Run every registered health check and alert on failures."""
    t0 = time.monotonic()

    async def _check() -> dict:
        from app.observability.health import get_health_registry

        health = await get_health_registry().check_all()
        unhealthy = [
            name for name, check in health.get("checks", {}).items()
            if check.get("status") == "unhealthy"
        ]
        degraded = [
            name for name, check in health.get("checks", {}).items()
            if check.get("status") == "degraded"
        ]
        if unhealthy:
            logger.warning(
                "component_health_unhealthy",
                components=unhealthy,
            )
        return {
            "overall": health.get("status"),
            "unhealthy": unhealthy,
            "degraded": degraded,
        }

    try:
        result = asyncio.run(_check())
        logger.info(
            "component_health_checked",
            overall=result["overall"],
            elapsed=round(time.monotonic() - t0, 2),
        )
        return {"task": "check_component_health", **result}
    except Exception as exc:
        logger.error("component_health_check_failed", error=str(exc))
        return {"task": "check_component_health", "error": str(exc)}


@celery_app.task(queue="default")
def task_prune_ops_data() -> dict:
    """Enforce retention on logs, spans, system metrics, and resolved alerts."""
    t0 = time.monotonic()

    async def _prune() -> dict:
        from app.observability.config import get_ops_settings
        from app.observability.logs import prune_old_logs

        settings = get_ops_settings()
        session = await _session()
        try:
            from sqlalchemy import delete

            from app.models.observability import (
                OpsAlert,
                OpsSpan,
                OpsSystemMetricSnapshot,
            )

            pruned = {}
            pruned["logs"] = await prune_old_logs(session, settings.log_retention_days)
            span_cutoff = datetime.now(UTC) - timedelta(days=settings.span_retention_days)
            pruned["spans"] = (await session.execute(
                delete(OpsSpan).where(OpsSpan.started_at < span_cutoff)
            )).rowcount or 0
            metrics_cutoff = datetime.now(UTC) - timedelta(days=settings.span_retention_days)
            pruned["system_metrics"] = (await session.execute(
                delete(OpsSystemMetricSnapshot).where(OpsSystemMetricSnapshot.timestamp < metrics_cutoff)
            )).rowcount or 0
            alert_cutoff = datetime.now(UTC) - timedelta(days=settings.alert_retention_days)
            pruned["resolved_alerts"] = (await session.execute(
                delete(OpsAlert).where(
                    OpsAlert.status == "resolved",
                    OpsAlert.resolved_at < alert_cutoff,
                )
            )).rowcount or 0
            await session.commit()
            return pruned
        finally:
            await session.close()

    try:
        result = asyncio.run(_prune())
        logger.info("ops_data_pruned", **result, elapsed=round(time.monotonic() - t0, 2))
        return {"task": "prune_ops_data", **result}
    except Exception as exc:
        logger.error("ops_data_prune_failed", error=str(exc))
        return {"task": "prune_ops_data", "error": str(exc)}
