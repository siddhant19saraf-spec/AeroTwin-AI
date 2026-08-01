import time
from typing import Any

from fastapi import Request, Response
from prometheus_client import REGISTRY, Counter, Gauge, Histogram, generate_latest
from starlette.middleware.base import BaseHTTPMiddleware

http_requests_total = Counter(
    "http_requests_total", "Total HTTP requests", ["method", "endpoint", "status"]
)
http_request_duration_seconds = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "endpoint"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0),
)
http_requests_in_flight = Gauge(
    "http_requests_in_flight", "Current HTTP requests in flight", ["method"]
)
db_query_duration_seconds = Histogram(
    "db_query_duration_seconds",
    "Database query duration in seconds",
    ["operation"],
    buckets=(0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0),
)
db_query_errors_total = Counter(
    "db_query_errors_total", "Total database query errors", ["operation"]
)
active_connections = Gauge(
    "active_connections", "Active WebSocket connections"
)
queue_depth = Gauge(
    "queue_depth", "Current queue depth", ["queue_name"]
)
workflow_duration_seconds = Histogram(
    "workflow_duration_seconds",
    "Workflow execution duration in seconds",
    ["workflow_type", "status"],
    buckets=(1, 5, 10, 30, 60, 120, 300, 600),
)


class PrometheusMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Any) -> Response:
        method = request.method
        path = request.url.path

        if path == "/metrics":
            return await call_next(request)

        http_requests_in_flight.labels(method=method).inc()
        start = time.perf_counter()

        try:
            response = await call_next(request)
            status = str(response.status_code)
            return response
        except Exception:
            status = "500"
            raise
        finally:
            duration = time.perf_counter() - start
            http_requests_total.labels(method=method, endpoint=path, status=status).inc()
            http_request_duration_seconds.labels(method=method, endpoint=path).observe(duration)
            http_requests_in_flight.labels(method=method).dec()


def prometheus_metrics_endpoint() -> Response:
    return Response(content=generate_latest(REGISTRY), media_type="text/plain")


def observe_db_query(operation: str, duration: float, error: bool = False) -> None:
    db_query_duration_seconds.labels(operation=operation).observe(duration)
    if error:
        db_query_errors_total.labels(operation=operation).inc()
