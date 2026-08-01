"""
AeroTwin AI — Request Timing Middleware

Measures and logs request duration. Adds X-Response-Time header
to all responses for client-side monitoring.

Design:
- Records start time before request enters the application.
- Computes elapsed time after response is generated.
- Logs slow requests (> 1s) at WARNING level for performance monitoring.
- Header enables frontend and load balancer visibility.
"""

import time

import structlog
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

logger = structlog.get_logger(__name__)

SLOW_REQUEST_THRESHOLD_MS = 1000


class TimingMiddleware(BaseHTTPMiddleware):
    """Middleware that adds response timing header and logs slow requests."""

    async def dispatch(self, request: Request, call_next) -> Response:
        start_time = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - start_time) * 1000

        response.headers["X-Response-Time"] = f"{elapsed_ms:.0f}ms"

        if elapsed_ms > SLOW_REQUEST_THRESHOLD_MS:
            logger.warning(
                "slow_request",
                method=request.method,
                path=request.url.path,
                duration_ms=round(elapsed_ms, 2),
                threshold_ms=SLOW_REQUEST_THRESHOLD_MS,
            )

        return response
