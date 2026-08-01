import logging
import time
from collections import defaultdict
from collections.abc import Generator
from contextlib import contextmanager
from typing import Any

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

logger = logging.getLogger(__name__)

_request_durations: dict[str, list[float]] = defaultdict(list)
_request_counts: dict[str, int] = defaultdict(int)
_error_counts: dict[str, int] = defaultdict(int)
_db_query_durations: dict[str, list[float]] = defaultdict(list)
_db_query_counts: dict[str, int] = defaultdict(int)

MAX_SAMPLES = 10_000


def _trim(container: list) -> None:
    while len(container) > MAX_SAMPLES:
        container.pop(0)


class MetricsMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Any) -> Response:
        method = request.method
        path = request.url.path
        key = f"{method}:{path}"
        start = time.monotonic()
        try:
            response = await call_next(request)
            return response
        except Exception:
            _error_counts[key] += 1
            raise
        finally:
            elapsed = (time.monotonic() - start) * 1000
            _request_durations[key].append(elapsed)
            _request_counts[key] += 1
            _trim(_request_durations[key])


def track_request_metrics(method: str, path: str, status_code: int, duration_ms: float) -> None:
    key = f"{method}:{path}"
    _request_durations[key].append(duration_ms)
    _request_counts[key] += 1
    if status_code >= 500:
        _error_counts[key] += 1
    _trim(_request_durations[key])


@contextmanager
def observe_db_query(operation: str) -> Generator[None, Any, None]:
    start = time.monotonic()
    try:
        yield
    finally:
        elapsed = (time.monotonic() - start) * 1000
        _db_query_durations[operation].append(elapsed)
        _db_query_counts[operation] += 1
        _trim(_db_query_durations[operation])


def get_metrics_snapshot() -> dict[str, Any]:
    return {
        "http": {
            method_path: {
                "count": _request_counts[method_path],
                "errors": _error_counts[method_path],
                "error_rate": (
                    _error_counts[method_path] / _request_counts[method_path]
                    if _request_counts[method_path] > 0
                    else 0.0
                ),
                "avg_duration_ms": (
                    sum(_request_durations[method_path]) / len(_request_durations[method_path])
                    if _request_durations[method_path]
                    else 0.0
                ),
                "p95_duration_ms": _percentile(sorted(_request_durations[method_path]), 95),
            }
            for method_path in _request_counts
        },
        "db": {
            op: {
                "count": _db_query_counts[op],
                "avg_duration_ms": (
                    sum(_db_query_durations[op]) / len(_db_query_durations[op])
                    if _db_query_durations[op]
                    else 0.0
                ),
                "p95_duration_ms": _percentile(sorted(_db_query_durations[op]), 95),
            }
            for op in _db_query_counts
        },
        "total_requests": sum(_request_counts.values()),
        "total_errors": sum(_error_counts.values()),
        "total_db_queries": sum(_db_query_counts.values()),
    }


def _percentile(sorted_values: list[float], p: int) -> float:
    if not sorted_values:
        return 0.0
    k = (len(sorted_values) - 1) * p / 100
    f = int(k)
    c = f + 1
    if c >= len(sorted_values):
        return sorted_values[-1]
    return sorted_values[f] + (k - f) * (sorted_values[c] - sorted_values[f])
