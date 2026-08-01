"""
AeroTwin AI — Request Logging Middleware

Logs every request and response with timing, status, and error information.
Attaches a unique request_id to each request for distributed tracing.
"""

import uuid
from time import time

import structlog
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

logger = structlog.get_logger(__name__)


class LoggingMiddleware(BaseHTTPMiddleware):
    """Middleware that logs all incoming requests and outbound responses."""

    async def dispatch(self, request: Request, call_next) -> Response:
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id

        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(
            request_id=request_id,
            method=request.method,
            path=request.url.path,
        )

        start_time = time()

        try:
            response = await call_next(request)
            elapsed_ms = (time() - start_time) * 1000

            logger.info(
                "request_completed",
                status_code=response.status_code,
                duration_ms=round(elapsed_ms, 2),
            )
            response.headers["X-Request-ID"] = request_id
            return response

        except Exception as exc:
            elapsed_ms = (time() - start_time) * 1000
            logger.exception(
                "request_failed",
                duration_ms=round(elapsed_ms, 2),
                error=str(exc),
            )
            raise
