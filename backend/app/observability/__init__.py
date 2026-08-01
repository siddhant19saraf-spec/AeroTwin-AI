"""Enterprise observability stack — tracing, health, logging, alerts, incidents.

Phase D14: Enterprise Observability & Site Reliability Engineering.
"""

from app.observability.alerts import AlertEngine, get_alert_engine
from app.observability.health import HealthCheck, HealthRegistry, HealthStatus, get_health_registry
from app.observability.incidents import IncidentService, get_incident_service
from app.observability.logs import (
    LOG_CATEGORIES,
    LogStore,
    capture_processor,
    categorize,
    get_log_store,
    prune_old_logs,
    recent_logs,
)
from app.observability.system import SystemMetricsSampler, get_system_metrics_sampler
from app.observability.tracing import (
    Span,
    SpanStore,
    TraceMiddleware,
    Tracer,
    attach_query_tracing,
    get_request_id,
    get_span_store,
    get_trace_id,
    get_tracer,
    setup_tracing,
)

__all__ = [
    "LOG_CATEGORIES",
    "AlertEngine",
    "HealthCheck",
    "HealthRegistry",
    "HealthStatus",
    "IncidentService",
    "LogStore",
    "Span",
    "SpanStore",
    "SystemMetricsSampler",
    "TraceMiddleware",
    "Tracer",
    "attach_query_tracing",
    "capture_processor",
    "categorize",
    "get_alert_engine",
    "get_health_registry",
    "get_incident_service",
    "get_log_store",
    "get_request_id",
    "get_span_store",
    "get_system_metrics_sampler",
    "get_trace_id",
    "get_tracer",
    "prune_old_logs",
    "recent_logs",
    "setup_tracing",
]
