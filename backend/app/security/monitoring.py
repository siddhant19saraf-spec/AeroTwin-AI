"""
AeroTwin AI — Security Monitor

Centralized security event logging and alerting. Records all security events
for audit and raises alerts for critical events.

Design:
- In-memory event store with configurable max entries
- Auto-pruning of old events
- Alert callbacks for critical events
- Integration point for external SIEM systems
"""

import asyncio
import logging
from collections import OrderedDict
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

from app.security.config import get_security_settings
from app.security.models import SecurityEvent

logger = logging.getLogger(__name__)


class SecurityMonitor:
    """Centralized security event monitoring and alerting."""

    def __init__(self, max_events: int = 10000) -> None:
        self._events: OrderedDict[str, SecurityEvent] = OrderedDict()
        self._max_events = max_events
        self._lock = asyncio.Lock()
        self._alert_callbacks: list[Callable[[SecurityEvent], None]] = []

    def register_alert_callback(self, callback: Callable[[SecurityEvent], None]) -> None:
        """Register a handler for security alerts."""
        self._alert_callbacks.append(callback)

    async def record_event(self, event: SecurityEvent) -> None:
        """Record a security event and trigger alerts if needed."""
        settings = get_security_settings()
        if not settings.security_log_all_events:
            return

        async with self._lock:
            self._events[event.id] = event
            while len(self._events) > self._max_events:
                self._events.popitem(last=False)

        log_data = {
            "event_type": event.event_type,
            "severity": event.severity,
            "actor": event.actor,
        }

        if event.severity == "critical":
            logger.critical("Security event: %s", event.event_type, extra=log_data)
            if settings.security_alert_on_critical:
                await self._trigger_alerts(event)
        elif event.severity == "warning":
            logger.warning("Security event: %s", event.event_type, extra=log_data)
            if settings.security_alert_on_warning:
                await self._trigger_alerts(event)
        elif event.severity == "error":
            logger.error("Security event: %s", event.event_type, extra=log_data)
        else:
            logger.info("Security event: %s", event.event_type, extra=log_data)

    async def _trigger_alerts(self, event: SecurityEvent) -> None:
        """Call all registered alert handlers."""
        for callback in self._alert_callbacks:
            try:
                callback(event)
            except Exception:
                logger.exception("Alert callback failed for event %s", event.id)

    async def get_events(self, event_type: str | None = None,
                          severity: str | None = None,
                          actor: str | None = None,
                          limit: int = 100) -> list[SecurityEvent]:
        """Get security events with optional filtering."""
        async with self._lock:
            events = list(self._events.values())
            if event_type:
                events = [e for e in events if e.event_type == event_type]
            if severity:
                events = [e for e in events if e.severity == severity]
            if actor:
                events = [e for e in events if e.actor == actor]
            return events[:limit]

    async def record_auth_event(self, event_type: str, actor: str = "system",
                                 details: dict[str, Any] | None = None,
                                 ip: str | None = None,
                                 user_agent: str | None = None,
                                 request_id: str | None = None) -> SecurityEvent:
        """Record an authentication-related security event."""
        event = SecurityEvent(
            event_type=event_type,
            severity="warning" if "failed" in event_type else "info",
            actor=actor,
            actor_type="user",
            details=details or {},
            ip_address=ip,
            user_agent=user_agent,
            request_id=request_id,
        )
        await self.record_event(event)
        return event

    async def record_security_event(self, event_type: str, severity: str = "info",
                                     actor: str = "system", details: dict[str, Any] | None = None,
                                     ip: str | None = None,
                                     resource: str | None = None) -> SecurityEvent:
        """Record a general security event."""
        event = SecurityEvent(
            event_type=event_type,
            severity=severity,
            actor=actor,
            actor_type="system",
            details=details or {},
            ip_address=ip,
            resource=resource,
        )
        await self.record_event(event)
        return event

    async def get_failed_logins(self, user_id: str | None = None) -> list[SecurityEvent]:
        """Get failed login events, optionally filtered by user."""
        async with self._lock:
            events = [
                e for e in self._events.values()
                if "login.failed" in e.event_type
            ]
            if user_id:
                events = [e for e in events if e.actor == user_id]
            return events[:100]

    async def detect_brute_force(self, ip: str, window_minutes: int = 15,
                                  threshold: int = 5) -> bool:
        """Detect brute force attempts from an IP address."""
        cutoff = datetime.now(UTC) - timedelta(minutes=window_minutes)
        async with self._lock:
            count = sum(
                1 for e in self._events.values()
                if e.ip_address == ip
                and "login.failed" in e.event_type
                and e.timestamp >= cutoff
            )
            return count >= threshold

    async def get_recent_alerts(self, minutes: int = 60) -> list[SecurityEvent]:
        """Get recent alert-level events (critical, warning)."""
        cutoff = datetime.now(UTC) - timedelta(minutes=minutes)
        async with self._lock:
            return [
                e for e in self._events.values()
                if e.severity in ("critical", "warning")
                and e.timestamp >= cutoff
            ]

    async def get_stats(self) -> dict[str, Any]:
        """Get aggregate statistics about recorded events."""
        async with self._lock:
            total = len(self._events)
            by_severity: dict[str, int] = {}
            by_type: dict[str, int] = {}
            for event in self._events.values():
                by_severity[event.severity] = by_severity.get(event.severity, 0) + 1
                by_type[event.event_type] = by_type.get(event.event_type, 0) + 1
            return {
                "total_events": total,
                "by_severity": by_severity,
                "by_type": by_type,
            }

    async def detect_token_reuse(self, token_jti: str) -> bool:
        """Check if a token JTI has been seen before (potential reuse)."""
        async with self._lock:
            for event in self._events.values():
                if event.details.get("token_jti") == token_jti:
                    return True
            return False


_security_monitor: SecurityMonitor | None = None


def get_security_monitor() -> SecurityMonitor:
    """Return the singleton SecurityMonitor instance."""
    global _security_monitor
    if _security_monitor is None:
        _security_monitor = SecurityMonitor()
    return _security_monitor
