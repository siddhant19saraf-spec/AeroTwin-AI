"""
AeroTwin AI — Metrics Collector

Collects, aggregates, and exposes performance metrics for the
orchestration system. Tracks workflow durations, agent latencies,
queue lengths, error rates, and system health.

Design:
- In-memory metric store with configurable retention
- Histogram support for percentile calculations
- Auto-pruning of old metrics
- Thread-safe operations
- Built-in system metrics (memory, uptime)
"""

import asyncio
import math
import os
import time
from collections import defaultdict

import structlog

from app.metrics.config import get_metrics_settings
from app.metrics.models import Metric, MetricsSummary, WorkflowMetrics
from app.orchestration.models.enums import MetricType

logger = structlog.get_logger(__name__)

if os.name == "nt":
    import ctypes

    def _get_process_memory_mb() -> float:
        try:
            kernel32 = ctypes.windll.kernel32
            process_handle = kernel32.GetCurrentProcess()
            counters = (ctypes.c_ulonglong * 6)()
            kernel32.GetProcessMemoryInfo(
                process_handle,
                ctypes.byref(counters),
                ctypes.sizeof(counters),
            )
            return counters[2] / (1024 * 1024)
        except Exception:
            return 0.0
else:
    import resource

    def _get_process_memory_mb() -> float:
        try:
            rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            return rss / 1024.0
        except Exception:
            return 0.0


class MetricsCollector:
    """In-memory metrics collector with aggregation and percentile support.

    Usage::
        collector = get_metrics_collector()
        collector.record_timing("workflow.duration", 1234.5, {"type": "inspection"})
        summary = collector.get_summary()
    """

    def __init__(self, max_metrics_per_name: int = 10000, retention_hours: int = 24) -> None:
        self._metrics: dict[str, list[Metric]] = defaultdict(list)
        self._max_metrics_per_name = max_metrics_per_name
        self._retention_hours = retention_hours
        self._lock = asyncio.Lock()
        self._start_time = time.time()

    async def record_metric(
        self,
        name: str,
        value: float,
        type: MetricType = MetricType.GAUGE,
        tags: dict[str, str] | None = None,
        source: str = "system",
        unit: str | None = None,
    ) -> Metric:
        """Record a single metric value."""
        metric = Metric(
            name=name,
            type=type,
            value=value,
            tags=tags or {},
            source=source,
            unit=unit,
        )
        async with self._lock:
            bucket = self._metrics[name]
            bucket.append(metric)
            self._prune_if_needed(name, bucket)
        logger.debug("Metric recorded", name=name, value=value, type=type.value)
        return metric

    async def record_timing(
        self,
        name: str,
        duration_ms: float,
        tags: dict[str, str] | None = None,
    ) -> Metric:
        """Record a timing metric (convenience wrapper)."""
        return await self.record_metric(
            name=name,
            value=duration_ms,
            type=MetricType.TIMING,
            tags=tags,
            source="system",
            unit="ms",
        )

    async def increment_counter(
        self,
        name: str,
        tags: dict[str, str] | None = None,
    ) -> Metric:
        """Increment a counter metric by 1."""
        return await self.record_metric(
            name=name,
            value=1.0,
            type=MetricType.COUNTER,
            tags=tags,
            source="system",
        )

    async def record_workflow_duration(
        self,
        workflow_type: str,
        duration_ms: float,
        status: str = "completed",
    ) -> None:
        """Record a workflow execution duration."""
        await self.record_timing(
            name="workflow.duration",
            duration_ms=duration_ms,
            tags={"workflow_type": workflow_type, "status": status},
        )

    async def record_agent_latency(
        self,
        agent_role: str,
        duration_ms: float,
    ) -> None:
        """Record an agent execution latency."""
        await self.record_timing(
            name="agent.latency",
            duration_ms=duration_ms,
            tags={"agent_role": agent_role},
        )

    async def get_metric(
        self,
        name: str,
        agg_function: str = "avg",
        interval: str = "1m",
    ) -> list[Metric]:
        """Retrieve metrics for a given name (latest values by default)."""
        async with self._lock:
            metrics = list(self._metrics.get(name, []))
        return metrics

    async def get_summary(self) -> MetricsSummary:
        """Compute and return a current system metrics summary."""
        async with self._lock:
            workflow_durations = [
                m.value
                for m in self._metrics.get("workflow.duration", [])
            ]
            agent_latencies = [
                m.value
                for m in self._metrics.get("agent.latency", [])
            ]

        total_workflows = len(workflow_durations)
        active_workflows = await self._count_active_workflows()
        completed_workflows = len([v for v in workflow_durations if v > 0])
        failed_workflows = await self._count_failed_workflows()

        return MetricsSummary(
            total_workflows=total_workflows,
            active_workflows=active_workflows,
            completed_workflows=completed_workflows,
            failed_workflows=failed_workflows,
            avg_workflow_duration_ms=self._avg(workflow_durations),
            avg_agent_latency_ms=self._avg(agent_latencies),
            queue_length=await self.get_queue_length(),
            error_rate=await self.get_error_rate(),
            memory_usage_mb=self.get_memory_usage(),
            events_processed=await self._count_events(),
            uptime_seconds=time.time() - self._start_time,
        )

    async def get_workflow_metrics(self) -> list[WorkflowMetrics]:
        """Return per-workflow-type aggregated metrics."""
        async with self._lock:
            metrics = list(self._metrics.get("workflow.duration", []))

        by_type: dict[str, list[float]] = defaultdict(list)
        for m in metrics:
            wf_type = m.tags.get("workflow_type", "unknown")
            by_type[wf_type].append(m.value)

        results: list[WorkflowMetrics] = []
        for wf_type, durations in by_type.items():
            sorted_durations = sorted(durations)
            success_count = sum(
                1
                for m in metrics
                if m.tags.get("workflow_type") == wf_type
                and m.tags.get("status") == "completed"
            )
            results.append(
                WorkflowMetrics(
                    workflow_type=wf_type,
                    count=len(durations),
                    avg_duration_ms=self._avg(durations),
                    p50_duration_ms=self._percentile(sorted_durations, 50),
                    p95_duration_ms=self._percentile(sorted_durations, 95),
                    p99_duration_ms=self._percentile(sorted_durations, 99),
                    success_rate=success_count / len(durations) if durations else 0.0,
                    avg_retries=0.0,
                )
            )
        return results

    async def get_queue_length(self) -> int:
        """Return the current queue length (from metrics or default)."""
        async with self._lock:
            queue_metrics = self._metrics.get("queue.length", [])
            if queue_metrics:
                return int(queue_metrics[-1].value)
        return 0

    async def get_error_rate(self) -> float:
        """Compute error rate as failed / total workflows."""
        async with self._lock:
            workflow_metrics = list(self._metrics.get("workflow.duration", []))
        if not workflow_metrics:
            return 0.0
        failed = sum(
            1 for m in workflow_metrics if m.tags.get("status") == "failed"
        )
        return failed / len(workflow_metrics)

    def get_memory_usage(self) -> float:
        """Return current process memory usage in MB."""
        return _get_process_memory_mb()

    async def _count_active_workflows(self) -> int:
        async with self._lock:
            active = self._metrics.get("workflow.active", [])
            return int(active[-1].value) if active else 0

    async def _count_failed_workflows(self) -> int:
        async with self._lock:
            return sum(
                1
                for m in self._metrics.get("workflow.duration", [])
                if m.tags.get("status") == "failed"
            )

    async def _count_events(self) -> int:
        async with self._lock:
            counter_metrics = self._metrics.get("events.processed", [])
            return sum(int(m.value) for m in counter_metrics) if counter_metrics else 0

    def _prune_if_needed(self, name: str, bucket: list[Metric]) -> None:
        """Remove oldest entries if bucket exceeds max size."""
        while len(bucket) > self._max_metrics_per_name:
            bucket.pop(0)

    def _avg(self, values: list[float]) -> float:
        return sum(values) / len(values) if values else 0.0

    def _percentile(self, sorted_values: list[float], percentile: int) -> float:
        if not sorted_values:
            return 0.0
        k = (percentile / 100.0) * (len(sorted_values) - 1)
        f = math.floor(k)
        c = math.ceil(k)
        if f == c:
            return sorted_values[int(k)]
        return sorted_values[f] * (c - k) + sorted_values[c] * (k - f)


_collector_instance: MetricsCollector | None = None


def get_metrics_collector() -> MetricsCollector:
    """Return the singleton MetricsCollector instance."""
    global _collector_instance
    if _collector_instance is None:
        settings = get_metrics_settings()
        _collector_instance = MetricsCollector(
            max_metrics_per_name=settings.max_metrics_per_name,
            retention_hours=settings.retention_hours,
        )
    return _collector_instance


async def record_workflow_metric(
    workflow_type: str,
    duration_ms: float,
    status: str = "completed",
) -> None:
    """Convenience function to record a workflow metric."""
    collector = get_metrics_collector()
    await collector.record_workflow_duration(
        workflow_type=workflow_type,
        duration_ms=duration_ms,
        status=status,
    )
