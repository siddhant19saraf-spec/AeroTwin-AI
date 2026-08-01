"""Distributed tracing — span store, tracer, HTTP middleware, DB query tracing.

Phase D14: Enterprise Observability & SRE.

Design:
- Spans are recorded synchronously into an in-memory SpanStore (fast path;
  no I/O on the request thread).
- A background flusher persists completed traces to PostgreSQL in batches.
- TraceMiddleware opens an ``http.request`` root span per request.
- attach_query_tracing() instruments SQLAlchemy engines: every cursor
  execution inside an active trace becomes a ``db.query`` child span.
- The same span stream powers API latency / error-rate metrics used by the
  alert engine and dashboards.

Persistence is best-effort (see persistence.py) — tracing never fails
requests, and works fully in-memory when no DB session factory is set.
"""

import asyncio
import threading
import time
import uuid
from contextvars import ContextVar
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

import structlog
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

logger = structlog.get_logger(__name__)

request_id_var: ContextVar[str] = ContextVar("request_id", default="")
trace_id_var: ContextVar[str] = ContextVar("trace_id", default="")
_span_id_var: ContextVar[str] = ContextVar("span_id", default="")


def get_request_id() -> str:
    return request_id_var.get()


def get_trace_id() -> str:
    return trace_id_var.get()


@dataclass
class Span:
    """A single trace span."""

    span_id: str
    trace_id: str
    name: str
    kind: str = "internal"
    service: str = "aerotwin-api"
    parent_span_id: str | None = None
    started_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    duration_ms: float = 0.0
    status: str = "ok"
    error: str | None = None
    attributes: dict[str, Any] = field(default_factory=dict)
    finished: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "span_id": self.span_id,
            "trace_id": self.trace_id,
            "parent_span_id": self.parent_span_id,
            "name": self.name,
            "kind": self.kind,
            "service": self.service,
            "started_at": self.started_at,
            "duration_ms": round(self.duration_ms, 2),
            "status": self.status,
            "error": self.error,
            "attributes": self.attributes,
        }


class SpanStore:
    """In-memory span store with per-trace caps and trace-level retrieval."""

    def __init__(self, max_traces: int = 1000, max_spans_per_trace: int = 200) -> None:
        self._spans: dict[str, Span] = {}
        self._traces: dict[str, list[Span]] = {}
        self._trace_order: list[str] = []
        self._max_traces = max_traces
        self._max_spans_per_trace = max_spans_per_trace
        self._lock = threading.Lock()

    def start(self, span: Span) -> None:
        with self._lock:
            trace = self._traces.setdefault(span.trace_id, [])
            if len(trace) >= self._max_spans_per_trace:
                return
            self._spans[span.span_id] = span
            trace.append(span)
            if span.trace_id not in self._trace_order:
                self._trace_order.append(span.trace_id)
                while len(self._trace_order) > self._max_traces:
                    evicted = self._trace_order.pop(0)
                    self._traces.pop(evicted, None)

    def finish(self, span: Span, status: str = "ok", error: str | None = None) -> None:
        if span.finished:
            return
        span.duration_ms = max(0.0, (time.monotonic() - getattr(span, "_started_monotonic", time.monotonic())) * 1000)
        span.status = status
        span.error = error
        span.finished = True

    def get_span(self, span_id: str) -> Span | None:
        return self._spans.get(span_id)

    def get_trace(self, trace_id: str) -> list[Span]:
        with self._lock:
            return list(self._traces.get(trace_id, []))

    def get_trace_tree(self, trace_id: str) -> dict[str, Any] | None:
        """Return the span tree for a trace (root + children recursion)."""
        spans = self.get_trace(trace_id)
        if not spans:
            return None
        by_id = {s.span_id: s for s in spans}
        roots = [s for s in spans if not s.parent_span_id or s.parent_span_id not in by_id]
        if not roots:
            roots = [spans[0]]

        def build(span: Span) -> dict[str, Any]:
            node = span.to_dict()
            node["children"] = [
                build(child) for child in spans if child.parent_span_id == span.span_id
            ]
            return node

        return {
            "trace_id": trace_id,
            "root": build(roots[0]),
            "span_count": len(spans),
            "total_duration_ms": round(max((s.duration_ms for s in spans), default=0.0), 2),
        }

    def get_recent_traces(self, limit: int = 50) -> list[dict[str, Any]]:
        """Summaries of the most recent traces that have a finished root span."""
        with self._lock:
            order = list(self._trace_order)
            summaries: list[dict[str, Any]] = []
            for trace_id in reversed(order):
                spans = self._traces.get(trace_id, [])
                if not spans:
                    continue
                root = spans[0]
                summary = {
                    "trace_id": trace_id,
                    "name": root.name,
                    "kind": root.kind,
                    "started_at": root.started_at,
                    "duration_ms": round(sum(s.duration_ms for s in spans), 2),
                    "span_count": len(spans),
                    "status": "error" if any(s.status == "error" for s in spans) else "ok",
                    "method": root.attributes.get("method"),
                    "path": root.attributes.get("path"),
                    "status_code": root.attributes.get("status_code"),
                }
                summaries.append(summary)
                if len(summaries) >= limit:
                    break
            return summaries

    def completed_trace_ids(self) -> list[str]:
        """Trace ids whose root span has finished and that are not yet persisted."""
        with self._lock:
            return [
                trace_id
                for trace_id in reversed(self._trace_order)
                if (spans := self._traces.get(trace_id)) and spans[0].finished
            ]

    def api_metrics(self, window_seconds: int = 300) -> dict[str, Any]:
        """API latency / error-rate metrics computed from http spans."""
        cutoff = time.monotonic() - window_seconds
        with self._lock:
            samples: list[float] = []
            errors = 0
            total = 0
            for span in self._spans.values():
                if span.kind != "http":
                    continue
                started = getattr(span, "_started_monotonic", None)
                if started is None or started < cutoff:
                    continue
                total += 1
                if span.status == "error":
                    errors += 1
                samples.append(span.duration_ms)
        if not total:
            return {
                "requests_total": 0,
                "error_rate": 0.0,
                "avg_latency_ms": 0.0,
                "p95_latency_ms": 0.0,
            }
        samples.sort()
        p95 = samples[min(len(samples) - 1, int(len(samples) * 0.95))]
        return {
            "requests_total": total,
            "error_rate": round(errors / total, 4),
            "avg_latency_ms": round(sum(samples) / len(samples), 2),
            "p95_latency_ms": round(p95, 2),
        }

    def clear(self) -> None:
        with self._lock:
            self._spans.clear()
            self._traces.clear()
            self._trace_order.clear()


class _SpanContext:
    """Context manager for a span; supports sync and async usage."""

    def __init__(
        self,
        tracer: "Tracer",
        span: Span,
        parent_span_id: str,
        old_trace_id: str,
        old_span_id: str,
    ) -> None:
        self._tracer = tracer
        self._span = span
        self._parent_span_id = parent_span_id
        self._old_trace_id = old_trace_id
        self._old_span_id = old_span_id

    @property
    def span(self) -> Span:
        return self._span

    def _enter(self) -> "_SpanContext":
        self._tracer._store.start(self._span)
        trace_id_var.set(self._span.trace_id)
        _span_id_var.set(self._span.span_id)
        return self

    def _exit(self, exc_type: Any, exc: Any, tb: Any) -> None:
        status = "error" if exc_type is not None else "ok"
        error = f"{exc_type.__name__}: {exc}" if exc_type is not None else None
        self._tracer._store.finish(self._span, status=status, error=error)
        trace_id_var.set(self._old_trace_id)
        _span_id_var.set(self._old_span_id)
        if self._span.trace_id:
            self._tracer._request_flush(self._span.trace_id)

    def __enter__(self) -> "_SpanContext":
        return self._enter()

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self._exit(exc_type, exc, tb)

    async def __aenter__(self) -> "_SpanContext":
        return self._enter()

    async def __aexit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self._exit(exc_type, exc, tb)


class Tracer:
    """Creates spans into a shared SpanStore."""

    def __init__(self, store: SpanStore, service_name: str = "aerotwin-api") -> None:
        self._store = store
        self._service_name = service_name
        self._flush_queue: asyncio.Queue[str] = asyncio.Queue(maxsize=500)

    @property
    def store(self) -> SpanStore:
        return self._store

    def start_span(
        self,
        name: str,
        *,
        kind: str = "internal",
        attributes: dict[str, Any] | None = None,
        parent_span_id: str | None = None,
    ) -> _SpanContext:
        current_trace = trace_id_var.get()
        current_span = _span_id_var.get()
        trace_id = current_trace or str(uuid.uuid4())
        parent = parent_span_id or current_span or None
        span = Span(
            span_id=str(uuid.uuid4()),
            trace_id=trace_id,
            name=name,
            kind=kind,
            service=self._service_name,
            parent_span_id=parent,
            attributes=attributes or {},
        )
        span._started_monotonic = time.monotonic()  # type: ignore[attr-defined]
        return _SpanContext(
            tracer=self,
            span=span,
            parent_span_id=parent,
            old_trace_id=current_trace,
            old_span_id=current_span,
        )

    def _request_flush(self, trace_id: str) -> None:
        try:
            self._flush_queue.put_nowait(trace_id)
        except asyncio.QueueFull:
            pass

    async def flusher_loop(self, interval: float = 5.0) -> None:
        """Background loop: persist completed traces in batches."""
        from app.models.observability import OpsSpan
        from app.observability.persistence import persist_batch

        while True:
            trace_ids: set[str] = set()
            for _ in range(200):
                try:
                    trace_ids.add(self._flush_queue.get_nowait())
                except asyncio.QueueEmpty:
                    break

            if trace_ids:
                batch: list[dict[str, Any]] = []
                for trace_id in trace_ids:
                    for span in self._store.get_trace(trace_id):
                        record = span.to_dict()
                        record["started_at"] = span.started_at
                        batch.append(record)
                        if len(batch) >= 500:
                            await self._persist_batch(batch, persist_batch, OpsSpan)
                            batch = []
                if batch:
                    await self._persist_batch(batch, persist_batch, OpsSpan)

            try:
                await asyncio.sleep(interval)
            except asyncio.CancelledError:
                return

    async def _persist_batch(self, batch: list[dict[str, Any]], persist_batch: Any, model: Any) -> None:
        async def writer(session: Any) -> None:
            rows = [model(**record) for record in batch]
            session.add_all(rows)
            await session.commit()

        await persist_batch(f"tracing.{model.__name__}", writer)


_tracer: Tracer | None = None


def setup_tracing(service_name: str = "aerotwin-api") -> Tracer:
    """Initialize (idempotently) the application tracer and span store."""
    global _tracer
    if _tracer is None:
        from app.observability.config import get_ops_settings

        settings = get_ops_settings()
        store = SpanStore(
            max_traces=settings.max_recent_traces,
            max_spans_per_trace=settings.max_trace_spans,
        )
        _tracer = Tracer(store, service_name=service_name)
        logger.info("tracing_initialized", service=service_name)
    return _tracer


def get_tracer() -> Tracer:
    if _tracer is None:
        return setup_tracing()
    return _tracer


def get_span_store() -> SpanStore:
    return get_tracer().store


_flusher_task: asyncio.Task | None = None


def start_background_flusher(interval: float = 5.0) -> asyncio.Task | None:
    """Start the background span persistence loop (idempotent)."""
    global _flusher_task
    if _flusher_task is None or _flusher_task.done():
        _flusher_task = asyncio.create_task(get_tracer().flusher_loop(interval))
    return _flusher_task


def stop_background_flusher() -> None:
    """Stop the background span persistence loop."""
    global _flusher_task
    if _flusher_task is not None:
        _flusher_task.cancel()
        _flusher_task = None


def reset_tracing() -> None:
    """Reset tracer state (used by tests for isolation)."""
    global _tracer, _flusher_task
    if _flusher_task is not None:
        _flusher_task.cancel()
        _flusher_task = None
    _tracer = None


class TraceMiddleware(BaseHTTPMiddleware):
    """Attaches request/trace ids and records an http.request root span."""

    async def dispatch(self, request: Request, call_next: Any) -> Response:
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        trace_id = request.headers.get("X-Trace-ID") or str(uuid.uuid4())
        request_id_var.set(request_id)
        trace_id_var.set(trace_id)

        tracer = get_tracer()
        span_ctx = tracer.start_span(
            "http.request",
            kind="http",
            attributes={
                "method": request.method,
                "path": request.url.path,
                "query": str(request.url.query) if request.url.query else "",
            },
        )

        started = time.perf_counter()
        response: Response | None = None
        error: BaseException | None = None
        try:
            response = await call_next(request)
            return response
        except Exception as exc:
            error = exc
            raise
        finally:
            duration_ms = (time.perf_counter() - started) * 1000
            span_ctx.span.attributes["duration_ms"] = round(duration_ms, 2)  # type: ignore[attr-defined]
            span_ctx.span.attributes["status_code"] = getattr(response, "status_code", None)  # type: ignore[attr-defined]
            if error is not None:
                span_ctx._exit(type(error), error, None)
            else:
                span_ctx._exit(None, None, None)
            if response is not None:
                response.headers["X-Request-ID"] = request_id
                response.headers["X-Trace-ID"] = trace_id
                response.headers["X-Response-Time-Ms"] = str(round(duration_ms, 2))


def attach_query_tracing(engine: Any, store: SpanStore | None = None) -> None:
    """Instrument an engine so every cursor execution inside a trace becomes a span.

    Also feeds the Prometheus db query histogram when enabled.
    """
    import sqlalchemy as sa

    from app.observability import prometheus

    sync_engine = engine.sync_engine if hasattr(engine, "sync_engine") else engine
    _pending: dict[int, tuple[float, str]] = {}


    def before_cursor_execute(conn: Any, cursor: Any, statement: str, parameters: Any, context: Any, executemany: bool) -> None:
        if not trace_id_var.get():
            return
        tid = id(conn)
        _pending[tid] = (time.monotonic(), statement)

    def after_cursor_execute(conn: Any, cursor: Any, statement: str, parameters: Any, context: Any, executemany: bool) -> None:
        tid = id(conn)
        pending = _pending.pop(tid, None)
        if not pending:
            return
        started_monotonic, _ = pending
        span_store = store or get_span_store()
        duration_ms = (time.monotonic() - started_monotonic) * 1000
        trace_id = trace_id_var.get()
        if not trace_id:
            return
        truncated = (statement or "")[:500]
        span = Span(
            span_id=str(uuid.uuid4()),
            trace_id=trace_id,
            name=f"db.query:{truncated.split()[-1][:40]}" if truncated else "db.query",
            kind="db.query",
            parent_span_id=_span_id_var.get() or None,
            attributes={"statement": truncated, "executemany": executemany},
        )
        span.duration_ms = round(duration_ms, 2)
        span.finished = True
        span_store.start(span)
        prometheus.observe_db_query("query", duration_ms / 1000.0, error=False)

    sa.event.listen(sync_engine, "before_cursor_execute", before_cursor_execute)
    sa.event.listen(sync_engine, "after_cursor_execute", after_cursor_execute)
    logger.info("db_query_tracing_attached", engine=str(engine))
