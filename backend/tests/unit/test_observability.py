from app.observability.health import HealthRegistry, HealthStatus, get_health_registry
from app.observability.metrics import (
    MetricsMiddleware,
    get_metrics_snapshot,
    observe_db_query,
    track_request_metrics,
)
from app.observability.tracing import get_request_id, get_trace_id, setup_tracing


class TestHealthRegistry:
    async def test_register_and_check(self):
        registry = HealthRegistry()
        registry.register("test", lambda: True)
        result = await registry.check_all()
        assert result["status"] == "healthy"
        assert result["checks"]["test"]["status"] == "healthy"

    async def test_unhealthy_check(self):
        registry = HealthRegistry()
        registry.register("failing", lambda: False)
        result = await registry.check_all()
        assert result["status"] == "unhealthy"

    async def test_async_check(self):
        registry = HealthRegistry()
        async def async_ok():
            return True
        registry.register("async_check", async_ok)
        result = await registry.check_all()
        assert result["checks"]["async_check"]["status"] == "healthy"

    async def test_timeout_check(self):
        registry = HealthRegistry()
        async def slow():
            import asyncio
            await asyncio.sleep(10)
            return True
        registry.register("slow", slow, timeout=0.1)
        result = await registry.check_all()
        assert result["checks"]["slow"]["status"] == "unhealthy"

    async def test_check_exception(self):
        registry = HealthRegistry()
        registry.register("broken", lambda: (_ for _ in ()).throw(ValueError("broken")))
        result = await registry.check_all()
        assert result["checks"]["broken"]["status"] == "unhealthy"

    async def test_get_check(self):
        registry = HealthRegistry()
        registry.register("exists", lambda: True)
        check = registry.get_check("exists")
        assert check is not None
        assert check.name == "exists"
        assert registry.get_check("nonexistent") is None

    async def test_multiple_checks(self):
        registry = HealthRegistry()
        registry.register("ok1", lambda: True)
        registry.register("ok2", lambda: True)
        result = await registry.check_all()
        assert result["status"] == "healthy"

    async def test_degraded_then_unhealthy(self):
        registry = HealthRegistry()
        registry.register("degraded", lambda: (HealthStatus.DEGRADED, "degraded"))
        registry.register("unhealthy", lambda: False)
        result = await registry.check_all()
        assert result["status"] == "unhealthy"

    async def test_singleton(self):
        r1 = get_health_registry()
        r2 = get_health_registry()
        assert r1 is r2


class TestTracing:
    def test_setup_tracing(self):
        setup_tracing("test-service")

    async def test_context_vars_default(self):
        rid = get_request_id()
        assert isinstance(rid, str)
        tid = get_trace_id()
        assert isinstance(tid, str)


class TestMetrics:
    def test_track_request_metrics(self):
        track_request_metrics("GET", "/test", 200, 10.0)
        snapshot = get_metrics_snapshot()
        assert snapshot["total_requests"] == 1
        assert snapshot["http"]["GET:/test"]["count"] == 1

    def test_track_error_metrics(self):
        track_request_metrics("POST", "/error", 500, 5.0)
        snapshot = get_metrics_snapshot()
        assert snapshot["http"]["POST:/error"]["errors"] == 1

    def test_observe_db_query(self):
        with observe_db_query("select"):
            pass
        snapshot = get_metrics_snapshot()
        assert snapshot["total_db_queries"] >= 1
        assert snapshot["db"]["select"]["count"] >= 1

    def test_multiple_endpoints(self):
        track_request_metrics("GET", "/a", 200, 1.0)
        track_request_metrics("POST", "/b", 201, 2.0)
        snapshot = get_metrics_snapshot()
        assert snapshot["http"]["GET:/a"]["count"] >= 1
        assert snapshot["http"]["POST:/b"]["count"] >= 1
        assert snapshot["total_requests"] >= 2

    def test_error_rate_calculation(self):
        track_request_metrics("GET", "/err", 500, 1.0)
        track_request_metrics("GET", "/err", 200, 1.0)
        snapshot = get_metrics_snapshot()
        assert snapshot["http"]["GET:/err"]["error_rate"] == 0.5

    def test_p95_percentile(self):
        for _ in range(100):
            track_request_metrics("GET", "/p95", 200, 10.0)
        snapshot = get_metrics_snapshot()
        assert snapshot["http"]["GET:/p95"]["p95_duration_ms"] == 10.0

    def test_metrics_middleware_class(self):
        assert MetricsMiddleware is not None
        assert issubclass(MetricsMiddleware, object)
