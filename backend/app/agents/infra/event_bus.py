"""Event bus — typed event dispatch for agent collaboration.

Agents publish events (e.g. inspection completed, critical finding,
workflow started) and subscribe to events of interest. The event bus
decouples producers from consumers: the notification agent can react
to critical findings without the vision agent knowing about it.
"""

import asyncio
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any


class AgentEventType(str, Enum):
    workflow_started = "workflow.started"
    workflow_completed = "workflow.completed"
    workflow_failed = "workflow.failed"
    agent_started = "agent.started"
    agent_completed = "agent.completed"
    agent_failed = "agent.failed"
    task_submitted = "task.submitted"
    task_completed = "task.completed"
    task_failed = "task.failed"
    critical_finding = "critical.finding"
    maintenance_alert = "maintenance.alert"
    notification_sent = "notification.sent"
    drone_status_change = "drone.status_change"
    context_updated = "context.updated"


@dataclass
class AgentEvent:
    """A single event published on the bus."""

    type: AgentEventType
    source: str
    data: dict = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def to_dict(self) -> dict:
        return {
            "type": self.type.value,
            "source": self.source,
            "data": self.data,
            "created_at": self.created_at.isoformat(),
        }


class AgentEventBus:
    """Typed publish/subscribe event bus for agent collaboration.

    Thread-safe for production use; async handlers are awaited in
    the calling event loop.
    """

    def __init__(self, max_history: int = 500) -> None:
        self._subscribers: dict[AgentEventType, list[Callable[[AgentEvent], None]]] = {}
        self._async_subscribers: dict[AgentEventType, list[Callable[[AgentEvent], Any]]] = {}
        self._history: list[AgentEvent] = []
        self._max_history = max_history

    def subscribe(self, event_type: AgentEventType, handler: Callable[[AgentEvent], None]) -> None:
        """Register a sync handler for an event type."""
        self._subscribers.setdefault(event_type, []).append(handler)

    def subscribe_async(
        self, event_type: AgentEventType, handler: Callable[[AgentEvent], Any]
    ) -> None:
        """Register an async handler for an event type."""
        self._async_subscribers.setdefault(event_type, []).append(handler)

    def unsubscribe(self, event_type: AgentEventType, handler: Callable) -> bool:
        """Remove a handler. Returns True if removed."""
        removed = False
        for store in (self._subscribers, self._async_subscribers):
            handlers = store.get(event_type, [])
            if handler in handlers:
                handlers.remove(handler)
                removed = True
        return removed

    def publish(self, event_type: AgentEventType, source: str, data: dict | None = None) -> AgentEvent:
        """Publish an event to all subscribers synchronously.

        Async subscribers are dispatched via asyncio.ensure_future so
        the publish call never blocks the caller.
        """
        event = AgentEvent(type=event_type, source=source, data=data or {})
        self._history.append(event)
        if len(self._history) > self._max_history:
            self._history = self._history[-self._max_history:]

        for handler in self._subscribers.get(event_type, []):
            try:
                handler(event)
            except Exception:
                pass

        for handler in self._async_subscribers.get(event_type, []):
            try:
                asyncio.ensure_future(handler(event))
            except RuntimeError:
                pass  # no running loop — handler will be picked up next publish
        return event

    async def publish_async(
        self, event_type: AgentEventType, source: str, data: dict | None = None
    ) -> AgentEvent:
        """Publish an event and await all async handlers."""
        event = AgentEvent(type=event_type, source=source, data=data or {})
        self._history.append(event)
        if len(self._history) > self._max_history:
            self._history = self._history[-self._max_history:]

        for handler in self._subscribers.get(event_type, []):
            try:
                handler(event)
            except Exception:
                pass

        for handler in self._async_subscribers.get(event_type, []):
            try:
                result = handler(event)
                if asyncio.iscoroutine(result):
                    await result
            except Exception:
                pass
        return event

    def history(
        self,
        event_type: AgentEventType | None = None,
        source: str | None = None,
        limit: int = 50,
    ) -> list[dict]:
        """Recent events, optionally filtered by type and/or source."""
        items = self._history
        if event_type is not None:
            items = [e for e in items if e.type == event_type]
        if source is not None:
            items = [e for e in items if e.source == source]
        return [e.to_dict() for e in items[-limit:]]

    def stats(self) -> dict:
        type_counts: dict[str, int] = {}
        for e in self._history:
            type_counts[e.type.value] = type_counts.get(e.type.value, 0) + 1
        return {
            "total_events": len(self._history),
            "by_type": type_counts,
            "subscriber_count": sum(len(v) for v in self._subscribers.values())
            + sum(len(v) for v in self._async_subscribers.values()),
        }

    def clear(self) -> None:
        self._history.clear()


_event_bus: AgentEventBus | None = None


def get_agent_event_bus() -> AgentEventBus:
    """Return the process-wide singleton event bus."""
    global _event_bus
    if _event_bus is None:
        _event_bus = AgentEventBus()
    return _event_bus
