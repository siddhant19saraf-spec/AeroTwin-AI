"""
AeroTwin AI — In-Process Async Event Bus

Provides publish/subscribe event distribution within the application process.
Supports typed event routing, async handlers, subscriber management,
and event filtering. Designed as the central nervous system connecting
all modules without direct coupling.

Design:
- Single EventBus singleton accessed via get_event_bus()
- Async dispatch to all registered handlers
- Event type pattern matching with wildcard support
- Fault isolation: handler exceptions don't affect other handlers
- Handlers can be async or sync functions
- Optional event history for replay/debugging
"""

import asyncio
import fnmatch
from collections import defaultdict
from collections.abc import AsyncIterator, Callable
from typing import Any

import structlog

from app.events.models import Event

logger = structlog.get_logger(__name__)

HandlerFunc = Callable[[Event], Any]


class EventBus:
    """In-process async event bus with wildcard subscription support.

    Usage::
        bus = get_event_bus()
        bus.subscribe("inspection.completed", my_handler)
        await bus.publish(event)
    """

    def __init__(self, max_history: int = 1000) -> None:
        self._subscribers: dict[str, list[HandlerFunc]] = defaultdict(list)
        self._history: list[Event] = []
        self._max_history = max_history
        self._lock = asyncio.Lock()
        self._total_published = 0
        self._total_errors = 0

    def subscribe(self, event_type: str, handler: HandlerFunc) -> None:
        """Register a handler for a given event type.

        Args:
            event_type: Exact event type or wildcard pattern (e.g. "inspection.*").
            handler: Async or sync callable accepting an Event.
        """
        self._subscribers[event_type].append(handler)
        logger.debug("Handler subscribed", event_type=event_type, handler=handler.__name__)

    def unsubscribe(self, event_type: str, handler: HandlerFunc) -> None:
        """Remove a previously registered handler."""
        if event_type in self._subscribers:
            self._subscribers[event_type] = [
                h for h in self._subscribers[event_type] if h is not handler
            ]
            logger.debug("Handler unsubscribed", event_type=event_type, handler=handler.__name__)

    def stream(self, categories: list[str] | None = None) -> AsyncIterator[Event]:
        """Return an async iterator of events matching the given categories.

        This is the async-iterator counterpart of ``subscribe`` for
        long-running listeners (SSE, WebSocket, notification consumers).
        The stream stays open until the consumer breaks out of it.

        Args:
            categories: Optional list of event categories to yield
                (e.g. ``["inspection", "workflow"]``). Yields all events
                when None.

        Returns:
            An async generator that yields ``Event`` objects.
        """
        queue: asyncio.Queue[Event] = asyncio.Queue(maxsize=1000)

        def _handler(event: Event) -> None:
            if categories is None or event.category.value in categories:
                queue.put_nowait(event)

        self.subscribe("*", _handler)

        async def _stream() -> AsyncIterator[Event]:
            try:
                while True:
                    yield await queue.get()
            finally:
                self.unsubscribe("*", _handler)

        return _stream()

    async def publish(self, event: Event) -> None:
        """Publish an event to all matching subscribers.

        Dispatch is fire-and-forget via asyncio.create_task to avoid
        blocking the publisher. Each handler runs in its own task so
        a single failing handler does not affect others.
        """
        async with self._lock:
            self._total_published += 1
            self._history.append(event)
            if len(self._history) > self._max_history:
                self._history.pop(0)

        logger.info(
            "Event published",
            event_type=event.type,
            category=event.category,
            source=event.source,
            correlation_id=event.correlation_id,
        )

        handlers = self._find_handlers(event.type)
        if not handlers:
            logger.debug("No handlers for event", event_type=event.type)
            return

        for handler in handlers:
            asyncio.create_task(self._dispatch_safe(handler, event))

    async def publish_batch(self, events: list[Event]) -> None:
        """Publish multiple events in sequence."""
        for event in events:
            await self.publish(event)

    def _find_handlers(self, event_type: str) -> list[HandlerFunc]:
        """Find all handlers matching the event type (supports wildcards)."""
        handlers: list[HandlerFunc] = []
        for pattern, pattern_handlers in self._subscribers.items():
            if fnmatch.fnmatch(event_type, pattern):
                handlers.extend(pattern_handlers)
        return handlers

    async def _dispatch_safe(self, handler: HandlerFunc, event: Event) -> None:
        """Execute a single handler with fault isolation."""
        try:
            result = handler(event)
            if asyncio.iscoroutine(result):
                await result
        except Exception:
            logger.exception(
                "Handler failed",
                event_type=event.type,
                handler=handler.__name__,
            )
            async with self._lock:
                self._total_errors += 1

    def get_history(
        self,
        event_type: str | None = None,
        limit: int = 100,
    ) -> list[Event]:
        """Return recent event history, optionally filtered by type."""
        if event_type is None:
            return list(self._history[-limit:])
        return [e for e in self._history[-limit:] if e.type == event_type]

    def get_subscriber_count(self) -> dict[str, int]:
        """Return number of handlers per pattern."""
        return {pattern: len(hs) for pattern, hs in self._subscribers.items()}

    def get_stats(self) -> dict[str, Any]:
        """Return bus statistics."""
        return {
            "total_published": self._total_published,
            "total_errors": self._total_errors,
            "history_size": len(self._history),
            "max_history": self._max_history,
            "subscriber_patterns": len(self._subscribers),
            "total_handlers": sum(len(hs) for hs in self._subscribers.values()),
        }

    def clear_history(self) -> None:
        """Clear all stored event history."""
        self._history.clear()


_bus_instance: EventBus | None = None


def get_event_bus() -> EventBus:
    """Return the singleton EventBus instance."""
    global _bus_instance
    if _bus_instance is None:
        _bus_instance = EventBus()
    return _bus_instance
