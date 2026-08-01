"""
AeroTwin AI — Audit Trail Recorder

Records every workflow action, agent decision, and system event
as an immutable audit entry. Supports querying, filtering, and
export of audit trails for compliance and debugging.

Design:
- In-memory ring buffer with optional database persistence
- Thread-safe append with asyncio.Lock
- Configurable max entries in memory
- Auto-pruning of oldest entries
- Structured entries with complete provenance
"""

import asyncio
from collections import defaultdict
from datetime import datetime
from typing import Any

import structlog

from app.audit.config import get_audit_settings
from app.audit.models import AuditEntry, AuditQuery

logger = structlog.get_logger(__name__)


class AuditRecorder:
    """In-memory audit trail recorder with ring buffer semantics.

    Usage::
        recorder = get_audit_recorder()
        await recorder.record(AuditEntry(action="workflow.started", ...))
        entries = recorder.query(AuditQuery(actor="system"))
    """

    def __init__(self, max_entries: int = 10000) -> None:
        self._entries: list[AuditEntry] = []
        self._max_entries = max_entries
        self._lock = asyncio.Lock()

    async def record(self, entry: AuditEntry) -> None:
        """Record an audit entry.

        Auto-prunes oldest entries if max_entries is exceeded.
        """
        async with self._lock:
            self._entries.append(entry)
            if len(self._entries) > self._max_entries:
                self._entries.pop(0)
        logger.debug("Audit entry recorded", action=entry.action, resource=entry.resource_type)

    async def query(self, query: AuditQuery) -> list[AuditEntry]:
        """Query audit entries with filters. Returns entries sorted by timestamp descending."""
        async with self._lock:
            results = list(self._entries)

        if query.actor:
            results = [e for e in results if e.actor == query.actor]
        if query.action:
            results = [e for e in results if e.action == query.action]
        if query.resource_type:
            results = [e for e in results if e.resource_type == query.resource_type]
        if query.resource_id:
            results = [e for e in results if e.resource_id == query.resource_id]
        if query.status:
            results = [e for e in results if e.status == query.status]
        if query.workflow_id:
            results = [e for e in results if e.workflow_id == query.workflow_id]
        if query.start_time:
            results = [e for e in results if e.timestamp >= query.start_time]
        if query.end_time:
            results = [e for e in results if e.timestamp <= query.end_time]

        results.sort(key=lambda e: e.timestamp, reverse=True)

        start = (query.page - 1) * query.page_size
        end = start + query.page_size
        return results[start:end]

    async def get_by_id(self, entry_id: str) -> AuditEntry | None:
        """Retrieve a single audit entry by its ID."""
        async with self._lock:
            for entry in self._entries:
                if entry.id == entry_id:
                    return entry
        return None

    async def get_by_workflow(self, workflow_id: str) -> list[AuditEntry]:
        """Retrieve all audit entries for a given workflow."""
        async with self._lock:
            return [e for e in self._entries if e.workflow_id == workflow_id]

    async def get_by_resource(
        self, resource_type: str, resource_id: str
    ) -> list[AuditEntry]:
        """Retrieve audit entries for a specific resource."""
        async with self._lock:
            return [
                e
                for e in self._entries
                if e.resource_type == resource_type and e.resource_id == resource_id
            ]

    async def get_stats(self) -> dict[str, Any]:
        """Return aggregate statistics about recorded entries."""
        async with self._lock:
            total = len(self._entries)
            action_counts: dict[str, int] = defaultdict(int)
            status_counts: dict[str, int] = defaultdict(int)
            resource_counts: dict[str, int] = defaultdict(int)

            for entry in self._entries:
                action_counts[entry.action] += 1
                status_counts[entry.status] += 1
                resource_counts[entry.resource_type] += 1

            return {
                "total_entries": total,
                "max_entries": self._max_entries,
                "actions": dict(action_counts),
                "statuses": dict(status_counts),
                "resources": dict(resource_counts),
            }

    async def export(
        self, start: datetime | None = None, end: datetime | None = None
    ) -> list[AuditEntry]:
        """Export audit entries within a time range."""
        async with self._lock:
            results = list(self._entries)
        if start:
            results = [e for e in results if e.timestamp >= start]
        if end:
            results = [e for e in results if e.timestamp <= end]
        return results

    async def clear(self) -> None:
        """Clear all audit entries."""
        async with self._lock:
            self._entries.clear()
        logger.info("Audit entries cleared")


_recorder_instance: AuditRecorder | None = None


def get_audit_recorder() -> AuditRecorder:
    """Return the singleton AuditRecorder instance."""
    global _recorder_instance
    if _recorder_instance is None:
        settings = get_audit_settings()
        _recorder_instance = AuditRecorder(max_entries=settings.max_entries)
    return _recorder_instance


async def record_audit_entry(
    action: str,
    resource_type: str,
    resource_id: str | None = None,
    actor: str = "system",
    actor_type: str = "system",
    agent: str | None = None,
    details: str | None = None,
    input_data: dict[str, Any] | None = None,
    output_data: dict[str, Any] | None = None,
    decision: str | None = None,
    duration_ms: float | None = None,
    confidence: float | None = None,
    status: str = "success",
    workflow_id: str | None = None,
    correlation_id: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> AuditEntry:
    """Convenience function to create and record an audit entry in one call.

    Args:
        action: The action performed (e.g. "workflow.started").
        resource_type: The type of resource affected.
        resource_id: Identifier of the resource.
        actor: Who performed the action.
        actor_type: Type of actor (user, agent, system).
        agent: Name of the agent (if actor_type is agent).
        details: Human-readable description.
        input_data: Input data for the action.
        output_data: Output data from the action.
        decision: Decision made by an agent.
        duration_ms: How long the action took.
        confidence: Confidence score of a decision.
        status: Status of the action (success, failure, etc.).
        workflow_id: Related workflow identifier.
        correlation_id: Correlation ID for tracing.
        ip_address: IP address of the requester.
        user_agent: User agent string.

    Returns:
        The created AuditEntry.
    """
    entry = AuditEntry(
        actor=actor,
        actor_type=actor_type,
        agent=agent,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details=details,
        input_data=input_data or {},
        output_data=output_data or {},
        decision=decision,
        duration_ms=duration_ms,
        confidence=confidence,
        status=status,
        workflow_id=workflow_id,
        correlation_id=correlation_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    recorder = get_audit_recorder()
    await recorder.record(entry)
    return entry
