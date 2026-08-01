"""Centralized structured logging — capture, categorize, persist, query.

Phase D14: Enterprise Observability & SRE.

Design:
- A sync structlog processor captures every structured log line into a
  thread-safe queue (no I/O on the caller's path).
- A background worker drains the queue and persists records to
  ops_logs in batches (best-effort persistence, see persistence.py).
- A bounded in-memory ring backs instant reads for the dashboard.
- Records are categorized (mission, drone, ai, auth, database, deployment,
  system, security, api) via logger name + event heuristics, with an
  explicit override supported.
"""

import asyncio
import threading
from collections import deque
from datetime import UTC, datetime, timedelta
from typing import Any

import structlog

from app.observability.config import get_ops_settings

logger = structlog.get_logger(__name__)

LOG_CATEGORIES = (
    "mission",
    "drone",
    "ai",
    "auth",
    "database",
    "deployment",
    "system",
    "security",
    "api",
)

# Heuristic category mapping based on logger name fragments.
_LOGGER_CATEGORY_HINTS: tuple[tuple[str, str], ...] = (
    ("app.mission", "mission"),
    ("app.drone", "drone"),
    ("app.agents", "ai"),
    ("app.mlops", "ai"),
    ("app.adk", "ai"),
    ("app.vision", "ai"),
    ("app.predict", "ai"),
    ("app.twin", "ai"),
    ("app.auth", "auth"),
    ("app.security", "auth"),
    ("app.database", "database"),
    ("sqlalchemy", "database"),
    ("sql", "database"),
    ("app.workers.tasks.deployment", "deployment"),
    ("app.deployment", "deployment"),
    ("app.audit", "security"),
    ("app.realtime", "api"),
    ("app.api", "api"),
)

_EVENT_CATEGORY_HINTS: tuple[tuple[str, str], ...] = (
    ("auth.login", "auth"),
    ("auth.logout", "auth"),
    ("auth.register", "auth"),
    ("auth.refresh", "auth"),
    ("token.", "auth"),
    ("mission.", "mission"),
    ("drone.", "drone"),
    ("telemetry", "drone"),
    ("deploy", "deployment"),
    ("migration", "database"),
    ("sql", "database"),
    ("db.", "database"),
    ("workflow", "ai"),
    ("agent.", "ai"),
    ("prediction", "ai"),
    ("inference", "ai"),
    ("model.", "ai"),
    ("explain", "ai"),
    ("audit", "security"),
    ("login_failed", "security"),
    ("http.request", "api"),
    ("request_", "api"),
)


def categorize(logger_name: str | None, event: str, level: str = "info") -> str:
    """Heuristic category derivation for a log record."""
    name = (logger_name or "").lower()
    evt = (event or "").lower()

    if "exception" in evt or "error" in evt or "failed" in evt:
        if "db" in name or "sqlalchemy" in name or "sql" in evt:
            return "database"
        if "auth" in name or "jwt" in name:
            return "auth"
        if "drone" in name or "telemetry" in name:
            return "drone"
        if "mission" in name:
            return "mission"
        if "agent" in name or "workflow" in name:
            return "ai"

    for fragment, category in _LOGGER_CATEGORY_HINTS:
        if fragment in name:
            return category

    for fragment, category in _EVENT_CATEGORY_HINTS:
        if fragment in evt:
            return category

    return "system"


class LogStore:
    """Central log capture + persistence + query store."""

    def __init__(self, max_recent: int = 1000) -> None:
        self._queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=10000)
        self._recent: deque[dict[str, Any]] = deque(maxlen=max_recent)
        self._lock = threading.Lock()
        self._worker_task: asyncio.Task | None = None
        self._dropped = 0

    def record(self, record: dict[str, Any]) -> None:
        """Enqueue a log record (safe to call from sync processors)."""
        try:
            self._queue.put_nowait(record)
        except asyncio.QueueFull:
            self._dropped += 1

    def recent_records(self, limit: int = 200) -> list[dict[str, Any]]:
        with self._lock:
            return list(self._recent)[-limit:]

    async def start_worker(self, poll_seconds: float = 0.5) -> None:
        if self._worker_task is not None and not self._worker_task.done():
            return
        self._worker_task = asyncio.create_task(self._worker_loop(poll_seconds))

    async def stop_worker(self) -> None:
        if self._worker_task is None:
            return
        self._worker_task.cancel()
        try:
            await self._worker_task
        except asyncio.CancelledError:
            pass
        self._worker_task = None
        await self.flush_pending()

    async def flush_pending(self) -> None:
        """Persist whatever remains in the queue."""
        batch: list[dict[str, Any]] = []
        while not self._queue.empty():
            try:
                batch.append(self._queue.get_nowait())
            except asyncio.QueueEmpty:
                break
        if batch:
            await self._persist(batch)

    async def _worker_loop(self, poll_seconds: float) -> None:

        while True:
            batch: list[dict[str, Any]] = []
            for _ in range(100):
                try:
                    batch.append(self._queue.get_nowait())
                except asyncio.QueueEmpty:
                    break
            if batch:
                await self._persist(batch)
                with self._lock:
                    self._recent.extend(batch)
            try:
                await asyncio.sleep(poll_seconds)
            except asyncio.CancelledError:
                return

    async def _persist(self, batch: list[dict[str, Any]]) -> None:
        from app.models.observability import OpsLogRecord

        async def writer(session: Any) -> None:
            rows = [OpsLogRecord(**record) for record in batch]
            session.add_all(rows)
            await session.commit()

        from app.observability.persistence import persist_batch

        await persist_batch("logging.ops_logs", writer)

    async def query(
        self,
        session: Any,
        *,
        category: str | None = None,
        level: str | None = None,
        search: str | None = None,
        start: datetime | None = None,
        end: datetime | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        from sqlalchemy import select

        from app.models.observability import OpsLogRecord

        stmt = select(OpsLogRecord).order_by(OpsLogRecord.timestamp.desc())
        if category:
            stmt = stmt.where(OpsLogRecord.category == category)
        if level:
            stmt = stmt.where(OpsLogRecord.level == level)
        if search:
            stmt = stmt.where(OpsLogRecord.message.ilike(f"%{search}%"))
        if start:
            stmt = stmt.where(OpsLogRecord.timestamp >= start)
        if end:
            stmt = stmt.where(OpsLogRecord.timestamp <= end)
        stmt = stmt.offset(offset).limit(limit)
        result = await session.execute(stmt)
        rows = result.scalars().all()
        return [
            {
                "id": str(row.id),
                "timestamp": row.timestamp,
                "level": row.level,
                "logger_name": row.logger_name,
                "category": row.category,
                "message": row.message,
                "request_id": row.request_id,
                "trace_id": row.trace_id,
                "method": row.method,
                "path": row.path,
                "status_code": row.status_code,
                "duration_ms": row.duration_ms,
                "agent": row.agent,
                "source": row.source,
                "data": row.data,
            }
            for row in rows
        ]

    async def stats(self, session: Any) -> dict[str, Any]:
        from sqlalchemy import func, select

        from app.models.observability import OpsLogRecord

        result = await session.execute(
            select(OpsLogRecord.category, OpsLogRecord.level, func.count())
            .group_by(OpsLogRecord.category, OpsLogRecord.level)
        )
        by_category: dict[str, int] = {}
        by_level: dict[str, int] = {}
        total = 0
        for category, level, count in result.all():
            by_category[category] = by_category.get(category, 0) + count
            by_level[level] = by_level.get(level, 0) + count
            total += count
        return {
            "total": total,
            "by_category": by_category,
            "by_level": by_level,
            "recent_buffered": len(self._recent),
            "dropped": self._dropped,
        }


def capture_processor(logger_: Any, method_name: str, event_dict: dict[str, Any]) -> dict[str, Any]:
    """structlog processor: mirror every record into the central LogStore."""
    try:
        store = get_log_store()
        event = str(event_dict.get("event", ""))
        level = str(event_dict.get("level") or method_name).upper()
        category = event_dict.get("category") or categorize(
            event_dict.get("logger"), event, level
        )
        record = {
            "timestamp": datetime.now(UTC),
            "level": level[:20],
            "logger_name": event_dict.get("logger") or event_dict.get("logger_name"),
            "category": category if category in LOG_CATEGORIES else "system",
            "message": event[:4000],
            "request_id": event_dict.get("request_id") or "",
            "trace_id": event_dict.get("trace_id") or "",
            "method": event_dict.get("method"),
            "path": event_dict.get("path"),
            "status_code": event_dict.get("status_code"),
            "duration_ms": event_dict.get("duration_ms"),
            "agent": event_dict.get("agent"),
            "source": event_dict.get("source") or event_dict.get("func_name"),
            "data": {k: v for k, v in event_dict.items() if k not in _SKIP_KEYS},
        }
        store.record(record)
    except Exception:
        pass
    return event_dict


_SKIP_KEYS = {
    "event",
    "logger",
    "logger_name",
    "category",
    "request_id",
    "trace_id",
    "duration_ms",
    "agent",
    "source",
    "timestamp",
    "level",
    "lineno",
    "module",
    "func_name",
}


_log_store: LogStore | None = None


def get_log_store() -> LogStore:
    global _log_store
    if _log_store is None:
        _log_store = LogStore(max_recent=get_ops_settings().max_recent_logs)
    return _log_store


def recent_logs(limit: int = 200) -> list[dict[str, Any]]:
    return get_log_store().recent_records(limit)


async def prune_old_logs(session: Any, retention_days: int) -> int:
    """Delete log records older than the retention window; returns count."""
    from sqlalchemy import delete

    from app.models.observability import OpsLogRecord

    cutoff = datetime.now(UTC) - timedelta(days=retention_days)
    result = await session.execute(delete(OpsLogRecord).where(OpsLogRecord.timestamp < cutoff))
    return result.rowcount or 0
