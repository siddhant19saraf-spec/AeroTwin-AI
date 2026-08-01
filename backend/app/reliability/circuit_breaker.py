import asyncio
import logging
from collections.abc import Callable
from datetime import UTC, datetime
from enum import Enum
from typing import Any

logger = logging.getLogger(__name__)


class CircuitState(str, Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class CircuitBreaker:
    def __init__(
        self,
        name: str,
        failure_threshold: int = 5,
        recovery_timeout: float = 30.0,
        half_open_max_calls: int = 3,
    ) -> None:
        self._name = name
        self._failure_threshold = failure_threshold
        self._recovery_timeout = recovery_timeout
        self._half_open_max_calls = half_open_max_calls
        self._state = CircuitState.CLOSED
        self._failure_count = 0
        self._last_failure_time: datetime | None = None
        self._half_open_calls = 0
        self._lock = asyncio.Lock()

    @property
    def name(self) -> str:
        return self._name

    @property
    def state(self) -> CircuitState:
        return self._state

    async def call(self, func: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        if self._state == CircuitState.OPEN:
            if self._last_failure_time and (
                datetime.now(UTC) - self._last_failure_time
            ).total_seconds() >= self._recovery_timeout:
                await self._transition_to_half_open()
            else:
                raise CircuitBreakerOpenError(f"Circuit '{self._name}' is OPEN")

        if self._state == CircuitState.HALF_OPEN:
            async with self._lock:
                if self._half_open_calls >= self._half_open_max_calls:
                    raise CircuitBreakerOpenError(
                        f"Circuit '{self._name}' is HALF_OPEN at capacity"
                    )
                self._half_open_calls += 1

        try:
            if asyncio.iscoroutinefunction(func):
                result = await func(*args, **kwargs)
            else:
                result = func(*args, **kwargs)
            await self._on_success()
            return result
        except Exception:
            await self._on_failure()
            raise

    async def _on_success(self) -> None:
        async with self._lock:
            self._failure_count = 0
            if self._state == CircuitState.HALF_OPEN:
                logger.info("Circuit '%s' recovered, transitioning to CLOSED", self._name)
                self._state = CircuitState.CLOSED
                self._half_open_calls = 0

    async def _on_failure(self) -> None:
        async with self._lock:
            self._failure_count += 1
            self._last_failure_time = datetime.now(UTC)
            if self._state == CircuitState.HALF_OPEN:
                logger.warning("Circuit '%s' failed in HALF_OPEN, returning to OPEN", self._name)
                self._state = CircuitState.OPEN
                self._half_open_calls = 0
            elif self._failure_count >= self._failure_threshold:
                logger.warning(
                    "Circuit '%s' opened after %d failures",
                    self._name, self._failure_count,
                )
                self._state = CircuitState.OPEN

    async def _transition_to_half_open(self) -> None:
        async with self._lock:
            logger.info("Circuit '%s' transitioning from OPEN to HALF_OPEN", self._name)
            self._state = CircuitState.HALF_OPEN
            self._half_open_calls = 0

    async def get_stats(self) -> dict[str, Any]:
        async with self._lock:
            return {
                "name": self._name,
                "state": self._state.value,
                "failure_count": self._failure_count,
                "failure_threshold": self._failure_threshold,
                "recovery_timeout": self._recovery_timeout,
                "last_failure": self._last_failure_time.isoformat() if self._last_failure_time else None,
            }


class CircuitBreakerOpenError(Exception):
    pass


_circuit_breakers: dict[str, CircuitBreaker] = {}


def get_circuit_breaker(name: str, **kwargs: Any) -> CircuitBreaker:
    if name not in _circuit_breakers:
        _circuit_breakers[name] = CircuitBreaker(name, **kwargs)
    return _circuit_breakers[name]
