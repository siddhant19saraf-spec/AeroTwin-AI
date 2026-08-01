import asyncio
import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class DeadLetterRecord:
    message_id: str
    queue: str
    payload: dict[str, Any]
    error: str
    error_type: str
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))
    retry_count: int = 0
    processed: bool = False


class DeadLetterQueue:
    def __init__(self, max_size: int = 10000) -> None:
        self._messages: list[DeadLetterRecord] = []
        self._max_size = max_size
        self._lock = asyncio.Lock()
        self._handlers: dict[str, list[Callable[[DeadLetterRecord], None]]] = {}

    async def push(
        self,
        message_id: str,
        queue: str,
        payload: dict[str, Any],
        error: str,
        error_type: str = "UnknownError",
        retry_count: int = 0,
    ) -> DeadLetterRecord:
        record = DeadLetterRecord(
            message_id=message_id,
            queue=queue,
            payload=payload,
            error=error,
            error_type=error_type,
            retry_count=retry_count,
        )
        async with self._lock:
            self._messages.append(record)
            while len(self._messages) > self._max_size:
                self._messages.pop(0)
        logger.warning(
            "Message %s dead-lettered to queue %s: %s",
            message_id, queue, error,
        )
        await self._dispatch(record)
        return record

    async def replay(self, message_id: str) -> DeadLetterRecord | None:
        async with self._lock:
            for record in self._messages:
                if record.message_id == message_id and not record.processed:
                    record.processed = True
                    return record
        return None

    async def get_all(self, queue: str | None = None, limit: int = 100) -> list[DeadLetterRecord]:
        async with self._lock:
            records = list(self._messages)
            if queue:
                records = [r for r in records if r.queue == queue]
            return records[:limit]

    async def get_stats(self) -> dict[str, Any]:
        async with self._lock:
            total = len(self._messages)
            by_queue: dict[str, int] = {}
            by_error: dict[str, int] = {}
            for r in self._messages:
                by_queue[r.queue] = by_queue.get(r.queue, 0) + 1
                by_error[r.error_type] = by_error.get(r.error_type, 0) + 1
            return {
                "total": total,
                "max_size": self._max_size,
                "by_queue": by_queue,
                "by_error_type": by_error,
            }

    async def clear(self, queue: str | None = None) -> int:
        async with self._lock:
            if queue:
                before = len(self._messages)
                self._messages = [r for r in self._messages if r.queue != queue]
                return before - len(self._messages)
            count = len(self._messages)
            self._messages.clear()
            return count

    def register_handler(self, queue: str, handler: Callable[[DeadLetterRecord], None]) -> None:
        if queue not in self._handlers:
            self._handlers[queue] = []
        self._handlers[queue].append(handler)

    async def _dispatch(self, record: DeadLetterRecord) -> None:
        handlers = self._handlers.get(record.queue, [])
        for handler in handlers:
            try:
                handler(record)
            except Exception:
                logger.exception("DLQ handler failed for %s", record.message_id)


_dlq: DeadLetterQueue | None = None


def get_dead_letter_queue() -> DeadLetterQueue:
    global _dlq
    if _dlq is None:
        _dlq = DeadLetterQueue()
    return _dlq
