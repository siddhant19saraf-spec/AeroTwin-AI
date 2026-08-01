import asyncio
import logging
from collections.abc import Callable
from typing import Any

logger = logging.getLogger(__name__)


class Bulkhead:
    def __init__(self, name: str, max_concurrent: int = 10, queue_size: int = 20) -> None:
        self._name = name
        self._semaphore = asyncio.Semaphore(max_concurrent)
        self._max_concurrent = max_concurrent
        self._queue_size = queue_size
        self._queue: list[asyncio.Future] = []

    @property
    def name(self) -> str:
        return self._name

    async def execute(self, func: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        if len(self._queue) >= self._queue_size:
            raise BulkheadFullError(f"Bulkhead '{self._name}' queue is full")

        loop = asyncio.get_event_loop()
        future = loop.create_future()
        self._queue.append(future)

        async with self._semaphore:
            self._queue.remove(future)
            try:
                if asyncio.iscoroutinefunction(func):
                    result = await func(*args, **kwargs)
                else:
                    result = func(*args, **kwargs)
                future.set_result(result)
                return result
            except Exception as e:
                future.set_exception(e)
                raise

    async def get_stats(self) -> dict[str, Any]:
        return {
            "name": self._name,
            "max_concurrent": self._max_concurrent,
            "queue_size_current": len(self._queue),
            "queue_size_max": self._queue_size,
        }


class BulkheadFullError(Exception):
    pass


_bulkheads: dict[str, Bulkhead] = {}


def get_bulkhead(name: str, **kwargs: Any) -> Bulkhead:
    if name not in _bulkheads:
        _bulkheads[name] = Bulkhead(name, **kwargs)
    return _bulkheads[name]
