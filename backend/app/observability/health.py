import asyncio
import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import Enum
from typing import Any

logger = logging.getLogger(__name__)


class HealthStatus(str, Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


@dataclass
class HealthCheck:
    name: str
    check_fn: Callable[[], Any] | None = None
    status: HealthStatus = HealthStatus.HEALTHY
    detail: str = ""
    last_checked: datetime | None = None
    timeout: float = 5.0


class HealthRegistry:
    def __init__(self) -> None:
        self._checks: dict[str, HealthCheck] = {}

    def register(self, name: str, check_fn: Callable[[], Any] | None = None, timeout: float = 5.0) -> None:
        self._checks[name] = HealthCheck(name=name, check_fn=check_fn, timeout=timeout)

    async def check_all(self) -> dict[str, Any]:
        results: dict[str, Any] = {}
        overall = HealthStatus.HEALTHY
        for name, check in self._checks.items():
            status = HealthStatus.HEALTHY
            detail = ""
            if check.check_fn:
                try:
                    result = await asyncio.wait_for(
                        _invoke(check.check_fn), timeout=check.timeout
                    )
                    if isinstance(result, tuple):
                        status, detail = result
                    elif result is False:
                        status = HealthStatus.UNHEALTHY
                except TimeoutError:
                    status = HealthStatus.UNHEALTHY
                    detail = "health check timed out"
                except Exception as e:
                    status = HealthStatus.UNHEALTHY
                    detail = str(e)
            check.status = status
            check.detail = detail
            check.last_checked = datetime.now(UTC)
            results[name] = {"status": status.value, "detail": detail}
            if status == HealthStatus.UNHEALTHY:
                overall = HealthStatus.UNHEALTHY
            elif status == HealthStatus.DEGRADED and overall != HealthStatus.UNHEALTHY:
                overall = HealthStatus.DEGRADED
        return {"status": overall.value, "checks": results}

    def get_check(self, name: str) -> HealthCheck | None:
        return self._checks.get(name)


async def _invoke(fn: Callable[[], Any]) -> Any:
    if asyncio.iscoroutinefunction(fn):
        return await fn()
    return fn()


_health_registry: HealthRegistry | None = None


def get_health_registry() -> HealthRegistry:
    global _health_registry
    if _health_registry is None:
        _health_registry = HealthRegistry()
    return _health_registry
