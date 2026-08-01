"""Ops API - health, metrics, logs, alerts, incidents, tracing, reliability.

Mounted at /api/v1/ops. Provides:
- GET  /ops/health              - system/component/dependency health
- GET  /ops/snapshot            - full live operations snapshot
- GET  /ops/system              - live system metrics + history
- GET  /ops/metrics/prometheus  - Prometheus exposition format
- GET  /ops/logs                - query centralized logs
- GET  /ops/logs/stats          - log counts by category/level
- GET  /ops/alerts              - list alerts
- PATCH /ops/alerts/{id}        - acknowledge/resolve an alert
- GET  /ops/alerts/rules        - list alert rules
- PATCH /ops/alerts/rules/{id}  - enable/disable or re-threshold a rule
- POST /ops/alerts/check        - run an alert evaluation scan
- GET  /ops/incidents           - list incidents
- GET  /ops/incidents/{id}      - incident detail
- GET  /ops/incidents/{id}/timeline - incident timeline
- GET  /ops/traces              - recent traces
- GET  /ops/traces/{trace_id}   - trace span tree
- GET  /ops/reliability         - circuit breakers, bulkheads, DLQ, retry,
                                 timeouts, degradation status
"""

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import require_permission
from app.dependencies import get_db_session
from app.observability.alerts import get_alert_engine
from app.observability.incidents import get_incident_service
from app.observability.logs import LOG_CATEGORIES, get_log_store
from app.ops.snapshot import get_ops_snapshot_service

router = APIRouter(prefix="/ops", tags=["Ops"])


@router.get("/health")
async def ops_health(
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("obs:metrics:read")),
):
    """Aggregated component health from the health registry."""
    snapshot = get_ops_snapshot_service()
    health = await snapshot.component_health()
    return {
        "status": health.get("status", "degraded"),
        "checks": health.get("checks", {}),
        "overall": health.get("status", "degraded"),
    }


@router.get("/snapshot")
async def ops_snapshot(
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("obs:dashboard:read")),
):
    """Full live operations snapshot for the dashboard overview."""
    return await get_ops_snapshot_service().collect(session)


@router.get("/system")
async def ops_system(
    minutes: int = Query(60, ge=5, le=1440),
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("obs:metrics:read")),
):
    """Live system metrics plus persisted history for charts."""
    snapshot = get_ops_snapshot_service()
    live = await snapshot.system_metrics()
    history = await snapshot.system_metric_history(session, minutes=minutes)
    return {"live": live, "history": history}


@router.get("/metrics/prometheus")
async def ops_prometheus_metrics(
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("obs:metrics:read")),
):
    """Prometheus text exposition of the platform metrics."""
    from app.observability import prometheus

    await _refresh_prometheus_gauges(session)
    return prometheus.prometheus_metrics_endpoint()


async def _refresh_prometheus_gauges(session: AsyncSession) -> None:
    from app.observability import prometheus

    try:
        snapshot = get_ops_snapshot_service()
        ws = snapshot.ws_stats()
        prometheus.active_connections.set(ws.get("connections", 0))
        queue = snapshot.queue_depth()
        if queue is not None:
            prometheus.queue_depth.labels(queue_name="workflows").set(queue)
    except Exception:
        pass


@router.get("/logs")
async def ops_logs(
    category: str | None = Query(None),
    level: str | None = Query(None, pattern="^(DEBUG|INFO|WARNING|ERROR|CRITICAL)$"),
    search: str | None = Query(None, max_length=200),
    minutes: int = Query(1440, ge=1, le=10080),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("obs:logs:read")),
):
    """Query centralized structured logs."""
    if category and category not in LOG_CATEGORIES:
        raise HTTPException(status_code=422, detail=f"invalid category: {category}")
    end = datetime.now(UTC)
    start = end - timedelta(minutes=minutes)
    store = get_log_store()
    return await store.query(
        session,
        category=category,
        level=level,
        search=search,
        start=start,
        end=end,
        limit=limit,
        offset=offset,
    )


@router.get("/logs/stats")
async def ops_log_stats(
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("obs:logs:read")),
):
    """Log volume statistics by category and level."""
    return await get_log_store().stats(session)


@router.get("/alerts")
async def ops_alerts(
    status: str | None = Query(None, pattern="^(firing|acknowledged|resolved)$"),
    severity: str | None = Query(None, pattern="^(critical|warning|info)$"),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("obs:alerts:read")),
):
    return await get_alert_engine().list_alerts(
        session, status=status, severity=severity, limit=limit, offset=offset
    )


@router.patch("/alerts/{alert_id}")
async def ops_alert_action(
    alert_id: UUID,
    body: dict[str, Any],
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("obs:alerts:write")),
):
    """Acknowledge or resolve an alert: {"action": "acknowledge"|"resolve", "by"/"note"}."""
    action = body.get("action")
    engine = get_alert_engine()
    if action == "acknowledge":
        result = await engine.acknowledge(session, alert_id, by=body.get("by"))
    elif action == "resolve":
        result = await engine.resolve_alert(session, alert_id, note=body.get("note"))
    else:
        raise HTTPException(status_code=422, detail="action must be acknowledge or resolve")
    if result is None:
        raise HTTPException(status_code=404, detail="alert not found")
    return result


@router.get("/alerts/rules")
async def ops_alert_rules(
    enabled: bool | None = Query(None),
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("obs:alerts:read")),
):
    return await get_alert_engine().list_rules(session, enabled=enabled)


@router.patch("/alerts/rules/{rule_id}")
async def ops_alert_rule_update(
    rule_id: UUID,
    body: dict[str, Any],
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("obs:alerts:write")),
):
    """Update a rule: {"enabled": bool, "threshold": float}."""
    result = await get_alert_engine().update_rule(
        session,
        rule_id,
        enabled=body.get("enabled"),
        threshold=body.get("threshold"),
    )
    if result is None:
        raise HTTPException(status_code=404, detail="rule not found")
    return result


@router.post("/alerts/check")
async def ops_alerts_check(
    body: dict[str, float] | None = None,
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("obs:alerts:write")),
):
    """Run an alert evaluation scan (defaults to an auto-built context)."""
    engine = get_alert_engine()
    if body is not None:
        context = {k: float(v) for k, v in body.items()}
    else:
        context = await _build_alert_context(session)
    return await engine.check(session, context)


async def _build_alert_context(session: AsyncSession) -> dict[str, float]:
    snapshot = get_ops_snapshot_service()
    context: dict[str, float] = {}
    health = await snapshot.component_health()
    status_order = {"healthy": 0.0, "degraded": 1.0, "unhealthy": 2.0}
    for name, check in health.get("checks", {}).items():
        context[f"health.{name}"] = status_order.get(check.get("status"), 1.0)
    context["health.components_unhealthy"] = float(
        sum(1 for c in health.get("checks", {}).values() if c.get("status") == "unhealthy")
    )
    system = await snapshot.system_metrics()
    if system.get("cpu"):
        context["system.cpu.percent"] = float(system["cpu"]["percent"])
    if system.get("memory"):
        context["system.memory.percent"] = float(system["memory"]["percent"])
    if system.get("disk"):
        context["system.disk.percent"] = float(system["disk"]["percent"])
    api = snapshot.api_metrics()
    context["api.error_rate"] = float(api.get("error_rate", 0.0))
    context["api.latency_p95_ms"] = float(api.get("p95_latency_ms", 0.0))
    ws = snapshot.ws_stats()
    context["ws.connections"] = float(ws.get("connections", 0))
    missions = await snapshot.mission_stats(session)
    rate = missions.get("success_rate")
    context["mission.failure_rate"] = float(1.0 - rate) if rate is not None else 0.0
    agents = await snapshot.agent_stats(session)
    agent_rate = agents.get("success_rate")
    context["agent.failure_rate"] = float(1.0 - agent_rate) if agent_rate is not None else 0.0
    context["mlops.drift_critical_findings"] = await _mlops_drift_findings(session)
    return context


async def _mlops_drift_findings(session: AsyncSession) -> float:
    try:
        from sqlalchemy import func, select

        from app.models.mlops import PredictionMetric

        result = await session.execute(
            select(func.count())
            .select_from(PredictionMetric)
            .where(PredictionMetric.status == "critical")
        )
        return float(result.scalar() or 0)
    except Exception:
        return 0.0


@router.get("/incidents")
async def ops_incidents(
    status: str | None = Query(None, pattern="^(open|investigating|resolved|closed)$"),
    severity: str | None = Query(None, pattern="^(critical|warning|info)$"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("obs:alerts:read")),
):
    return await get_incident_service().list_incidents(
        session, status=status, severity=severity, limit=limit, offset=offset
    )


@router.get("/incidents/{incident_id}")
async def ops_incident_detail(
    incident_id: UUID,
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("obs:alerts:read")),
):
    incident = await get_incident_service().get(session, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="incident not found")
    return incident


@router.get("/incidents/{incident_id}/timeline")
async def ops_incident_timeline(
    incident_id: UUID,
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("obs:alerts:read")),
):
    return await get_incident_service().get_timeline(session, incident_id)


@router.get("/traces")
async def ops_traces(
    limit: int = Query(50, ge=1, le=200),
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("obs:tracing:read")),
):
    """Recent trace summaries from the span store."""
    from app.observability.tracing import get_span_store

    return get_span_store().get_recent_traces(limit=limit)


@router.get("/traces/{trace_id}")
async def ops_trace_detail(
    trace_id: str,
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("obs:tracing:read")),
):
    """Span tree for a trace (from span store; falls back to DB)."""
    from sqlalchemy import select

    from app.models.observability import OpsSpan
    from app.observability.tracing import get_span_store

    store = get_span_store()
    tree = store.get_trace_tree(trace_id)
    if tree is not None:
        return tree

    result = await session.execute(
        select(OpsSpan).where(OpsSpan.trace_id == trace_id).order_by(OpsSpan.started_at)
    )
    spans = result.scalars().all()
    if not spans:
        raise HTTPException(status_code=404, detail="trace not found")
    by_id = {s.span_id: s for s in spans}
    root = next((s for s in spans if not s.parent_span_id or s.parent_span_id not in by_id), spans[0])

    def build(span: OpsSpan) -> dict[str, Any]:
        return {
            **{
                k: getattr(span, k)
                for k in ("span_id", "trace_id", "parent_span_id", "name", "kind", "service")
            },
            "started_at": span.started_at,
            "duration_ms": span.duration_ms,
            "status": span.status,
            "error": span.error,
            "attributes": span.attributes,
            "children": [
                build(child)
                for child in spans
                if child.parent_span_id == span.span_id
            ],
        }

    return {
        "trace_id": trace_id,
        "root": build(root),
        "span_count": len(spans),
        "total_duration_ms": round(sum(s.duration_ms for s in spans), 2),
    }


@router.get("/reliability")
async def ops_reliability(
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("obs:reliability:read")),
):
    """Reliability subsystem status: breakers, bulkheads, DLQ, retries,
    timeouts, and degradation state."""
    from app.reliability import (
        get_bulkhead,
        get_circuit_breaker,
        get_dead_letter_queue,
        get_degradation_manager,
        get_retry_tracker,
        get_timeout_tracker,
    )

    breakers = []
    try:
        for breaker in get_circuit_breaker._circuit_breakers.values():
            breakers.append(await breaker.get_stats())
    except Exception:
        pass
    bulkheads = []
    try:
        for bulkhead in get_bulkhead._bulkheads.values():
            bulkheads.append(await bulkhead.get_stats())
    except Exception:
        pass
    try:
        dlq = await get_dead_letter_queue().get_stats()
    except Exception:
        dlq = {}

    manager = get_degradation_manager()
    return {
        "circuit_breakers": breakers,
        "bulkheads": bulkheads,
        "dead_letter_queue": dlq,
        "retry_tracker": get_retry_tracker().get_stats(),
        "timeout_tracker": get_timeout_tracker().get_stats(),
        "degraded_components": manager.list_status(),
        "degradation_policies": manager.list_policies(),
    }
