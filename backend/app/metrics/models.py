from datetime import datetime
from uuid import uuid4

from pydantic import BaseModel, Field

from app.orchestration.models.enums import MetricType


class Metric(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    type: MetricType
    value: float
    tags: dict[str, str] = {}
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    source: str = "system"
    unit: str | None = None


class MetricQuery(BaseModel):
    name: str | None = None
    source: str | None = None
    tags: dict[str, str] = {}
    start_time: datetime | None = None
    end_time: datetime | None = None
    agg_function: str = "avg"  # avg, sum, min, max, count, p50, p95, p99
    interval: str = "1m"  # aggregation interval


class MetricsSummary(BaseModel):
    total_workflows: int = 0
    active_workflows: int = 0
    completed_workflows: int = 0
    failed_workflows: int = 0
    avg_workflow_duration_ms: float = 0.0
    avg_agent_latency_ms: float = 0.0
    queue_length: int = 0
    error_rate: float = 0.0
    memory_usage_mb: float = 0.0
    events_processed: int = 0
    uptime_seconds: float = 0.0


class WorkflowMetrics(BaseModel):
    workflow_type: str
    count: int
    avg_duration_ms: float
    p50_duration_ms: float
    p95_duration_ms: float
    p99_duration_ms: float
    success_rate: float
    avg_retries: float
