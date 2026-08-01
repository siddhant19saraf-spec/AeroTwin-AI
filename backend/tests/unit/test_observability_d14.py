"""Phase D14 — observability core: system sampler, tracing spans,
database query tracing, centralized log capture/persistence/query."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text

from app.observability import logs as logs_module
from app.observability.logs import LogStore, categorize
from app.observability.persistence import configure_session_factory
from app.observability.system import SystemMetricsSampler
from app.observability.tracing import (
    SpanStore,
    Tracer,
    attach_query_tracing,
    reset_tracing,
)


@pytest.fixture(autouse=True)
def _reset_ops_state():
    reset_tracing()
    yield
    reset_tracing()


@pytest.fixture
def fresh_log_store(monkeypatch):
    store = LogStore(max_recent=50)
    monkeypatch.setattr(logs_module, "get_log_store", lambda: store)
    return store


# ── System metrics sampler ────────────────────────────────────────────────

class TestSystemMetricsSampler:
    async def test_sample_returns_system_groups(self, monkeypatch):
        sampler = SystemMetricsSampler()
        monkeypatch.setattr(
            "app.observability.system.psutil",
            None,
        )
        monkeypatch.setattr(
            "app.observability.system._PSUTIL_AVAILABLE",
            False,
        )
        data = await sampler.sample()
        assert data["psutil_available"] is False
        assert data["cpu"] is None
        assert data["gpu"] is None

    async def test_sample_with_mocked_psutil(self, monkeypatch):
        class FakeMem:
            total = 16 * 1024**3
            used = 8 * 1024**3
            available = 8 * 1024**3
            percent = 50.0

        class FakeDisk:
            total = 10 * 1024**3
            used = 5 * 1024**3
            free = 5 * 1024**3
            percent = 50.0

        class FakeProc:
            def cpu_percent(self, interval=None):
                return 2.5

            def memory_info(self):
                return type("MI", (), {"rss": 123 * 1024**2})()

            def num_threads(self):
                return 12

            def open_files(self):
                return []

        fake = type(
            "FakePSUtil",
            (),
            {
                "cpu_percent": lambda interval=0.1: 42.0,
                "cpu_count": lambda logical=True: 8,
                "virtual_memory": lambda: FakeMem(),
                "disk_usage": lambda path: FakeDisk(),
                "Process": lambda: FakeProc(),
            },
        )
        monkeypatch.setattr("app.observability.system.psutil", fake)
        sampler = SystemMetricsSampler()
        data = await sampler.sample()
        assert data["cpu"]["percent"] == 42.0
        assert data["cpu"]["cores"] == 8
        assert data["memory"]["percent"] == 50.0
        assert data["disk"]["percent"] == 50.0
        assert data["process"]["memory_rss_mb"] == 123.0
        assert data["process"]["threads"] == 12
        assert "network" in data


# ── Span store / tracer / tree ────────────────────────────────────────────

class TestTracingSpans:
    def test_span_store_records_and_builds_tree(self):
        store = SpanStore(max_traces=10, max_spans_per_trace=20)
        tracer = Tracer(store, service_name="aerotwin-api")
        with tracer.start_span("http.request", kind="http", attributes={"method": "GET"}) as root:
            root.span.attributes["status_code"] = 200
            with tracer.start_span("db.query", kind="db.query", attributes={"statement": "SELECT 1"}) as child:
                assert child.span.parent_span_id == root.span.span_id
            with tracer.start_span("agent.run", kind="agent") as agent:
                assert agent.span.parent_span_id == root.span.span_id

        assert root.span.finished
        tree = store.get_trace_tree(root.span.trace_id)
        assert tree is not None
        assert tree["span_count"] == 3
        assert len(tree["root"]["children"]) == 2
        assert tree["root"]["kind"] == "http"

    def test_get_recent_traces_summaries(self):
        store = SpanStore(max_traces=10)
        tracer = Tracer(store)
        with tracer.start_span("http.request", kind="http", attributes={"method": "GET", "path": "/x"}) as root:
            pass
        summaries = store.get_recent_traces(limit=10)
        assert len(summaries) == 1
        assert summaries[0]["trace_id"] == root.span.trace_id
        assert summaries[0]["kind"] == "http"
        assert summaries[0]["method"] == "GET"

    def test_api_metrics_from_http_spans(self):
        store = SpanStore(max_traces=10)
        tracer = Tracer(store)
        with tracer.start_span("http.request", kind="http") as a:
            pass
        with tracer.start_span("http.request", kind="http") as b:
            b._exit(ValueError, ValueError("boom"), None)
        metrics = store.api_metrics(window_seconds=300)
        assert metrics["requests_total"] == 2
        assert metrics["error_rate"] == 0.5
        assert metrics["p95_latency_ms"] >= 0

    async def test_db_query_tracing_attaches_spans(self):
        from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
        from sqlalchemy.pool import StaticPool

        engine = create_async_engine(
            "sqlite+aiosqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        store = SpanStore(max_traces=10)
        tracer = Tracer(store)
        attach_query_tracing(engine, store=store)
        factory = async_sessionmaker(engine, expire_on_commit=False)

        async with factory() as session:
            with tracer.start_span("http.request", kind="http"):
                await session.execute(text("SELECT 1"))

        summaries = store.get_recent_traces(1)
        assert len(summaries) == 1
        spans = store.get_trace(summaries[0]["trace_id"])
        kinds = {s.kind for s in spans}
        assert "db.query" in kinds
        query_span = next(s for s in spans if s.kind == "db.query")
        assert "SELECT" in query_span.attributes["statement"]
        await engine.dispose()


# ── Log capture / persistence / query ─────────────────────────────────────

class TestLogStore:
    async def test_categorize_heuristics(self):
        assert categorize("app.mission.manager", "mission.started") == "mission"
        assert categorize("app.drone.telemetry", "packet") == "drone"
        assert categorize("app.auth.service", "auth.login.success") == "auth"
        assert categorize("app.predict.service", "prediction.completed") == "ai"
        assert categorize("sqlalchemy.engine", "BEGIN") == "database"
        assert categorize("random.module", "something else") == "system"

    async def test_capture_processor_builds_record(self, fresh_log_store):
        event_dict = {
            "event": "request_completed",
            "method": "GET",
            "path": "/api/v1/health",
            "status_code": 200,
            "request_id": "req-1",
        }
        logs_module.capture_processor(None, "info", event_dict)
        assert fresh_log_store._queue.qsize() == 1
        record = fresh_log_store._queue.get_nowait()
        assert record["category"] == "api"
        assert record["level"] == "INFO"
        assert record["message"] == "request_completed"
        assert record["request_id"] == "req-1"
        assert record["data"]["method"] == "GET"

    async def test_persist_and_query(self, db_session, fresh_log_store, monkeypatch):
        factory = async_sessionmaker_from(db_session)
        configure_session_factory(factory)
        monkeypatch.setattr(
            "app.observability.persistence._async_session_factory", factory
        )
        fresh_log_store.record(
            {
                "timestamp": datetime.now(UTC),
                "level": "ERROR",
                "logger_name": "app.mission",
                "category": "mission",
                "message": "mission aborted",
                "request_id": "r1",
                "trace_id": "t1",
                "data": {"code": 42},
            }
        )
        await fresh_log_store.flush_pending()

        rows = await fresh_log_store.query(db_session, category="mission")
        assert len(rows) == 1
        assert rows[0]["message"] == "mission aborted"
        assert rows[0]["category"] == "mission"
        assert rows[0]["data"]["code"] == 42

        searched = await fresh_log_store.query(db_session, search="aborted")
        assert len(searched) == 1
        missing = await fresh_log_store.query(db_session, search="nonexistent")
        assert len(missing) == 0

        stats = await fresh_log_store.stats(db_session)
        assert stats["total"] == 1
        assert stats["by_category"].get("mission") == 1
        assert stats["by_level"].get("ERROR") == 1

    async def test_prune_old_logs(self, db_session, fresh_log_store, monkeypatch):
        factory = async_sessionmaker_from(db_session)
        configure_session_factory(factory)
        monkeypatch.setattr(
            "app.observability.persistence._async_session_factory", factory
        )
        from app.models.observability import OpsLogRecord

        old = datetime.now(UTC) - timedelta(days=30)
        db_session.add(OpsLogRecord(
            timestamp=old, level="INFO", category="system", message="old"
        ))
        await db_session.commit()

        pruned = await logs_module.prune_old_logs(db_session, retention_days=7)
        assert pruned == 1
        remaining = await fresh_log_store.query(db_session)
        assert len(remaining) == 0


def async_sessionmaker_from(db_session):
    """Build an async_sessionmaker bound to the test engine."""
    engine = db_session.get_bind()
    from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker

    if not isinstance(engine, AsyncEngine):
        engine = AsyncEngine(engine)
    return async_sessionmaker(bind=engine, class_=type(db_session), expire_on_commit=False)
