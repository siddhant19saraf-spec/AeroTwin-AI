"""
AeroTwin AI — Event Middleware

FastAPI middleware that automatically publishes events for certain
request/response patterns. Captures route completion events for
inspection, prediction, and other domain operations.
"""

import logging

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.events.dispatcher import dispatch_event
from app.events.models import EventCategory

logger = logging.getLogger(__name__)


class EventPublishMiddleware(BaseHTTPMiddleware):
    """FastAPI middleware that publishes route completion events.

    Captures request path, method, and status code to emit domain
    events for observable operations (inspections, predictions, etc.).
    """

    async def dispatch(
        self, request: Request, call_next: callable
    ) -> Response:
        response = await call_next(request)

        route_name = request.url.path
        if self._should_emit_event(route_name, response.status_code):
            await self._emit_route_event(request, response)

        return response

    def _should_emit_event(self, path: str, status_code: int) -> bool:
        """Determine if a route should generate an event."""
        domain_paths = (
            "/api/v1/inspections",
            "/api/v1/predictions",
            "/api/v1/maintenance",
            "/api/v1/reports",
            "/api/v1/notifications",
        )
        return path.startswith(domain_paths) and status_code < 500

    async def _emit_route_event(
        self, request: Request, response: Response
    ) -> None:
        """Publish an event for the given request/response pair."""
        path = request.url.path
        method = request.method
        status_code = response.status_code

        event_type = f"route.{method.lower()}.{status_code}"
        category = self._infer_category(path)

        await dispatch_event(
            event_type=event_type,
            category=category,
            source="middleware",
            data={
                "path": path,
                "method": method,
                "status_code": status_code,
            },
        )

    def _infer_category(self, path: str) -> EventCategory:
        """Map a URL path to an EventCategory."""
        if "/inspections" in path:
            return EventCategory.INSPECTION
        if "/predictions" in path:
            return EventCategory.PREDICTION
        if "/maintenance" in path:
            return EventCategory.MAINTENANCE
        if "/reports" in path:
            return EventCategory.WORKFLOW
        if "/notifications" in path:
            return EventCategory.NOTIFICATION
        return EventCategory.SYSTEM


async def emit_route_event(
    request: Request,
    response: Response,
    event_type: str | None = None,
    category: EventCategory | None = None,
) -> None:
    """Helper to emit a route event from anywhere (e.g., inside route handlers)."""
    await dispatch_event(
        event_type=event_type or f"route.{request.method.lower()}",
        category=category or EventCategory.SYSTEM,
        source="route",
        data={
            "path": str(request.url.path),
            "method": request.method,
            "status_code": response.status_code,
        },
    )
