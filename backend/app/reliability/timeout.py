"""Timeout management — with_timeout with graceful degradation policies.

Phase D14: Enterprise Observability & SRE.

Enforces execution deadlines around sync/async callables. On timeout the
caller chooses: raise, degrade (return a fixed fallback), or fallback to a
callable (sync/async). All outcomes are tracked for the reliability API.
"""

import asyncio
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import structlog

logger = structlog.get_logger(__name__)


@dataclass
class TimeoutPolicy:
    """Timeout behaviour specification."""

    timeout_seconds: float
    on_timeout: str = "raise"  # raise | degrade | fallback
    fallback: Any = None  # value or sync/async callable used for degrade/fallback
    degrade_description: str = ""


class TimeoutTracker:
    """Counters for timeout outcomes per operation."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._stats: dict[str, dict[str, Any]] = {}

    def record(self, operation: str, *, timed_out: bool, degraded: bool) -> None:
        with self._lock:
            stat = self._stats.setdefault(
                operation,
                {
                    "calls": 0,
                    "timeouts": 0,
                    "degraded": 0,
                    "last_timeout": None,
                },
            )
            stat["calls"] += 1
            if timed_out:
                stat["timeouts"] += 1
                stat["last_timeout"] = time.time()
            if degraded:
                stat["degraded"] += 1

    def get_stats(self) -> dict[str, Any]:
        with self._lock:
            return {k: dict(v) for k, v in self._stats.items()}

    def reset(self) -> None:
        with self._lock:
            self._stats.clear()


_timeout_tracker: TimeoutTracker | None = None


def get_timeout_tracker() -> TimeoutTracker:
    global _timeout_tracker
    if _timeout_tracker is None:
        _timeout_tracker = TimeoutTracker()
    return _timeout_tracker


async def _resolve_fallback(fallback: Any) -> Any:
    if callable(fallback):
        result = fallback()
        if asyncio.iscoroutine(result):
            return await result
        return result
    return fallback


async def with_timeout(
    fn: Callable[..., Any],
    *,
    policy: TimeoutPolicy,
    operation: str = "operation",
) -> Any:
    """Execute ``fn`` under the given timeout policy.

    - on_timeout="raise": re-raise asyncio.TimeoutError.
    - on_timeout="degrade": log and return the fallback value.
    - on_timeout="fallback": invoke the fallback callable (sync/async).
    """
    tracker = get_timeout_tracker()

    async def _run() -> Any:
        result = fn()
        if asyncio.iscoroutine(result):
            return await result
        return result

    try:
        result = await asyncio.wait_for(_run(), timeout=policy.timeout_seconds)
        tracker.record(operation, timed_out=False, degraded=False)
        return result
    except TimeoutError:
        degraded = policy.on_timeout in ("degrade", "fallback")
        tracker.record(operation, timed_out=True, degraded=degraded)
        if policy.on_timeout == "raise":
            raise
        logger.warning(
            "timeout_degraded",
            operation=operation,
            timeout_seconds=policy.timeout_seconds,
            policy=policy.on_timeout,
            description=policy.degrade_description,
        )
        return await _resolve_fallback(policy.fallback)
