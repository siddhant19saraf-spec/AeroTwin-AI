"""Tests for the Metrics Collector module."""

import pytest

from app.metrics.collector import MetricsCollector, get_metrics_collector, record_workflow_metric
from app.metrics.models import Metric, MetricsSummary, WorkflowMetrics
from app.orchestration.models.enums import MetricType

# ── Fixtures ──────────────────────────────────────────────────────────────

@pytest.fixture
def collector() -> MetricsCollector:
    return MetricsCollector(max_metrics_per_name=100, retention_hours=24)


# ── Metric Model Tests ────────────────────────────────────────────────────


class TestMetric:
    def test_creation(self):
        m = Metric(name="test.metric", type=MetricType.GAUGE, value=42.0)
        assert m.name == "test.metric"
        assert m.value == 42.0
        assert m.id is not None
        assert m.source == "system"

    def test_with_tags(self):
        m = Metric(name="test", type=MetricType.COUNTER, value=1, tags={"env": "prod"})
        assert m.tags["env"] == "prod"

    def test_with_unit(self):
        m = Metric(name="latency", type=MetricType.TIMING, value=100.0, unit="ms")
        assert m.unit == "ms"

    def test_default_timestamp(self):
        m = Metric(name="test", type=MetricType.GAUGE, value=1)
        assert m.timestamp is not None

    def test_all_metric_types(self):
        for mt in MetricType:
            m = Metric(name=f"test.{mt.value}", type=mt, value=1.0)
            assert m.type == mt


class TestMetricsSummary:
    def test_defaults(self):
        s = MetricsSummary()
        assert s.total_workflows == 0
        assert s.active_workflows == 0
        assert s.avg_workflow_duration_ms == 0.0
        assert s.error_rate == 0.0

    def test_with_values(self):
        s = MetricsSummary(
            total_workflows=10,
            active_workflows=3,
            completed_workflows=7,
            failed_workflows=1,
            avg_workflow_duration_ms=1234.5,
            avg_agent_latency_ms=50.0,
            queue_length=5,
            error_rate=0.1,
            memory_usage_mb=256.0,
            events_processed=1000,
            uptime_seconds=3600.0,
        )
        assert s.total_workflows == 10
        assert s.error_rate == 0.1


class TestWorkflowMetrics:
    def test_defaults(self):
        wm = WorkflowMetrics(
            workflow_type="inspection",
            count=0,
            avg_duration_ms=0.0,
            p50_duration_ms=0.0,
            p95_duration_ms=0.0,
            p99_duration_ms=0.0,
            success_rate=0.0,
            avg_retries=0.0,
        )
        assert wm.workflow_type == "inspection"
        assert wm.count == 0


# ── MetricsCollector Tests ────────────────────────────────────────────────


class TestMetricsCollector:
    async def test_record_metric(self, collector: MetricsCollector):
        m = await collector.record_metric("test.metric", 42.0, MetricType.GAUGE)
        assert isinstance(m, Metric)
        assert m.value == 42.0

    async def test_increment_counter(self, collector: MetricsCollector):
        m = await collector.increment_counter("my.counter")
        assert m.type == MetricType.COUNTER
        assert m.value == 1.0

    async def test_increment_counter_with_tags(self, collector: MetricsCollector):
        m = await collector.increment_counter("my.counter", tags={"source": "test"})
        assert m.tags["source"] == "test"

    async def test_record_timing(self, collector: MetricsCollector):
        m = await collector.record_timing("request.duration", 150.0, tags={"endpoint": "/api"})
        assert m.type == MetricType.TIMING
        assert m.value == 150.0
        assert m.unit == "ms"

    async def test_get_summary_empty(self, collector: MetricsCollector):
        summary = await collector.get_summary()
        assert isinstance(summary, MetricsSummary)
        assert summary.total_workflows == 0

    async def test_get_summary_with_data(self, collector: MetricsCollector):
        await collector.record_workflow_duration("inspection", 1000.0, "completed")
        await collector.record_workflow_duration("inspection", 2000.0, "completed")
        await collector.record_agent_latency("vision", 50.0)
        await collector.record_agent_latency("twin", 75.0)

        summary = await collector.get_summary()
        assert summary.total_workflows >= 2
        assert summary.avg_workflow_duration_ms > 0
        assert summary.avg_agent_latency_ms > 0

    async def test_record_workflow_duration(self, collector: MetricsCollector):
        await collector.record_workflow_duration("inspection", 1500.0, "completed")
        metrics = await collector.get_metric("workflow.duration")
        assert len(metrics) == 1
        assert metrics[0].tags["workflow_type"] == "inspection"
        assert metrics[0].tags["status"] == "completed"

    async def test_record_agent_latency(self, collector: MetricsCollector):
        await collector.record_agent_latency("vision_inspector", 250.0)
        metrics = await collector.get_metric("agent.latency")
        assert len(metrics) == 1
        assert metrics[0].tags["agent_role"] == "vision_inspector"

    async def test_get_workflow_metrics(self, collector: MetricsCollector):
        for i in range(5):
            await collector.record_workflow_duration("inspection", float(1000 + i * 100), "completed")
        wf_metrics = await collector.get_workflow_metrics()
        assert len(wf_metrics) >= 1
        assert wf_metrics[0].workflow_type == "inspection"
        assert wf_metrics[0].count >= 5

    async def test_get_queue_length_default(self, collector: MetricsCollector):
        length = await collector.get_queue_length()
        assert length == 0

    async def test_get_queue_length_from_metric(self, collector: MetricsCollector):
        await collector.record_metric("queue.length", 5.0, MetricType.GAUGE)
        length = await collector.get_queue_length()
        assert length == 5

    async def test_get_error_rate_zero(self, collector: MetricsCollector):
        rate = await collector.get_error_rate()
        assert rate == 0.0

    async def test_get_error_rate_with_data(self, collector: MetricsCollector):
        await collector.record_workflow_duration("type1", 100.0, "completed")
        await collector.record_workflow_duration("type1", 200.0, "failed")
        rate = await collector.get_error_rate()
        assert rate == 0.5

    async def test_get_memory_usage(self, collector: MetricsCollector):
        mem = collector.get_memory_usage()
        assert isinstance(mem, float)

    async def test_record_metric_with_tags(self, collector: MetricsCollector):
        m = await collector.record_metric(
            "test", 100.0, MetricType.GAUGE,
            tags={"env": "test", "region": "us-east"},
        )
        assert m.tags["env"] == "test"
        assert m.tags["region"] == "us-east"

    async def test_pruning(self, collector: MetricsCollector):
        for i in range(150):
            await collector.record_metric("pruned", float(i), MetricType.COUNTER)
        metrics = await collector.get_metric("pruned")
        assert len(metrics) <= 100

    async def test_avg_calculation(self, collector: MetricsCollector):
        for v in [10.0, 20.0, 30.0]:
            await collector.record_metric("values", v, MetricType.GAUGE)
        summary = await collector.get_summary()
        assert summary.avg_workflow_duration_ms == 0.0

    async def test_percentile_calculation(self, collector: MetricsCollector):
        sorted_vals = [1.0, 2.0, 3.0, 4.0, 5.0]
        p50 = collector._percentile(sorted_vals, 50)
        p95 = collector._percentile(sorted_vals, 95)
        assert p50 == 3.0
        assert p95 == 4.8

    async def test_convenience_record_workflow_metric(self):
        await record_workflow_metric("inspection", 2000.0, "completed")
        collector = get_metrics_collector()
        metrics = await collector.get_metric("workflow.duration")
        assert len(metrics) >= 1

    async def test_summary_counts(self, collector: MetricsCollector):
        await collector.record_workflow_duration("a", 100.0, "completed")
        await collector.record_workflow_duration("b", 200.0, "failed")
        summary = await collector.get_summary()
        assert summary.total_workflows >= 2
