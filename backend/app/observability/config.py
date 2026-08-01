"""Observability settings — retention, scan intervals, feature toggles.

Phase D14: Enterprise Observability & SRE.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings


class OpsSettings(BaseSettings):
    """Runtime configuration for the observability stack."""

    model_config = {"env_prefix": "AEROTWIN_OPS_"}

    log_retention_days: int = 7
    span_retention_days: int = 3
    alert_retention_days: int = 30
    system_metrics_interval_seconds: int = 30
    alert_scan_interval_seconds: int = 60
    max_recent_logs: int = 1000
    max_recent_traces: int = 500
    max_trace_spans: int = 2000
    log_queue_poll_seconds: float = 0.5
    trace_flush_interval_seconds: float = 5.0
    prometheus_enabled: bool = True
    degrade_on_critical: bool = True
    service_name: str = "aerotwin-api"


@lru_cache(maxsize=1)
def get_ops_settings() -> OpsSettings:
    return OpsSettings()
