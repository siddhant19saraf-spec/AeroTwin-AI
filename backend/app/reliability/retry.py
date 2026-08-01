"""Automatic retry with configurable backoff — with_retry.

Phase D14: Enterprise Observability & SRE.

Deterministic, test-friendly retry utility supporting sync and async
callables, exponential/linear/fixed backoff, optional jitter, and
selective exception retry.
"""

import asyncio
import random
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import structlog

logger = structlog.get_logger(__name__)


class RetryExhaustedError(Exception):
    """Raised when all attempts fail."""

    def __init__(self, operation: str, attempts: int, last_error: Exception) -> None:
        super().__init__(f"operation '{operation}' failed after {attempts} attempts: {last_error}")
        self.operation = operation
        self.attempts = attempts
        self.last_error = last_error


@dataclass
class RetryConfig:
    """Retry policy."""

    max_attempts: int = 3
    base_delay: float = 0.1
    max_delay: float = 5.0
    backoff: str = "exponential"  # exponential | linear | fixed
    jitter: bool = False
    retry_on: tuple[type[Exception], ...] | Callable[[Exception], bool] = (Exception,)


def _delay_for(config: RetryConfig, attempt: int) -> float:
    """Delay before the given attempt (1-based)."""
    if config.backoff == "exponential":
        delay = config.base_delay * (2 ** (attempt - 1))
    elif config.backoff == "linear":
        delay = config.base_delay * attempt
    else:  # fixed
        delay = config.base_delay
    delay = min(delay, config.max_delay)
    if config.jitter:
        delay = random.uniform(0.0, delay)
    return delay


def _should_retry(config: RetryConfig, exc: Exception) -> bool:
    if callable(config.retry_on):
        return bool(config.retry_on(exc))
    return isinstance(exc, config.retry_on)


class RetryTracker:
    """Counters for retry activity per operation."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._stats: dict[str, dict[str, Any]] = {}

    def record(self, operation: str, *, attempts: int, success: bool) -> None:
        with self._lock:
            stat = self._stats.setdefault(
                operation,
                {
                    "attempts_total": 0,
                    "successes": 0,
                    "failures": 0,
                    "retried_attempts": 0,
                    "last_attempt": time.time(),
                },
            )
            stat["attempts_total"] += attempts
            stat["successes" if success else "failures"] += 1
            if attempts > 1:
                stat["retried_attempts"] += attempts - 1
            stat["last_attempt"] = time.time()

    def get_stats(self) -> dict[str, Any]:
        with self._lock:
            return {k: dict(v) for k, v in self._stats.items()}

    def reset(self) -> None:
        with self._lock:
            self._stats.clear()


_retry_tracker: RetryTracker | None = None


def get_retry_tracker() -> RetryTracker:
    global _retry_tracker
    if _retry_tracker is None:
        _retry_tracker = RetryTracker()
    return _retry_tracker


async def with_retry(
    fn: Callable[..., Any],
    *,
    config: RetryConfig | None = None,
    operation: str = "operation",
    on_retry: Callable[[int, float, Exception], None] | None = None,
) -> Any:
    """Execute ``fn`` with automatic retries per ``config``.

    Supports sync and async callables. Returns the first successful result
    or raises RetryExhaustedError once attempts are exhausted.
    """
    config = config or RetryConfig()
    tracker = get_retry_tracker()
    last_error: Exception | None = None

    for attempt in range(1, config.max_attempts + 1):
        try:
            result = fn()
            if asyncio.iscoroutine(result):
                result = await result
            tracker.record(operation, attempts=attempt, success=True)
            return result
        except Exception as exc:
            last_error = exc
            if attempt >= config.max_attempts or not _should_retry(config, exc):
                break
            delay = _delay_for(config, attempt)
            if on_retry is not None:
                try:
                    on_retry(attempt, delay, exc)
                except Exception:
                    pass
            logger.info(
                "retry_scheduled",
                operation=operation,
                attempt=attempt,
                max_attempts=config.max_attempts,
                delay_seconds=round(delay, 3),
                error=str(exc),
            )
            await asyncio.sleep(delay)

    tracker.record(operation, attempts=config.max_attempts, success=False)
    raise RetryExhaustedError(operation, config.max_attempts, last_error or Exception("unknown"))
