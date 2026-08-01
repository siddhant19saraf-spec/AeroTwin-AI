"""Incident management â€” incidents and their timeline entries.

Phase D14: Enterprise Observability & SRE.

Incidents are auto-opened by the AlertEngine when alerts fire and closed
when the underlying condition recovers. Every state change is recorded as
a timeline entry so operators get a full incident narrative.
"""

from datetime import UTC, datetime
from typing import Any

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.observability import OpsIncident, OpsIncidentTimelineEntry

logger = structlog.get_logger(__name__)

INCIDENT_STATUSES = ("open", "investigating", "resolved", "closed")


class IncidentService:
    """Persists incidents and their timeline."""

    async def open(
        self,
        session: AsyncSession,
        *,
        title: str,
        severity: str,
        source: str | None,
        summary: str,
        meta: dict[str, Any] | None = None,
    ) -> OpsIncident:
        now = datetime.now(UTC)
        incident = OpsIncident(
            title=title,
            severity=severity,
            status="open",
            source=source,
            summary=summary,
            started_at=now,
            meta=meta or {},
        )
        session.add(incident)
        await session.flush()
        await self.add_timeline(
            session,
            incident.id,
            event_type="opened",
            message=f"Incident opened: {title}",
            severity=severity,
            data={"source": source, "summary": summary},
        )
        await session.commit()
        await session.refresh(incident)
        return incident

    async def add_timeline(
        self,
        session: AsyncSession,
        incident_id: Any,
        *,
        event_type: str,
        message: str,
        severity: str | None = None,
        actor: str | None = None,
        data: dict[str, Any] | None = None,
    ) -> OpsIncidentTimelineEntry:
        entry = OpsIncidentTimelineEntry(
            incident_id=incident_id,
            event_type=event_type,
            message=message[:4000],
            severity=severity,
            actor=actor,
            created_at=datetime.now(UTC),
            data=data or {},
        )
        session.add(entry)
        await session.flush()
        return entry

    async def set_status(
        self,
        session: AsyncSession,
        incident_id: Any,
        *,
        status: str,
        message: str | None = None,
        actor: str | None = None,
    ) -> OpsIncident | None:
        if status not in INCIDENT_STATUSES:
            raise ValueError(f"invalid incident status: {status}")
        result = await session.execute(
            select(OpsIncident).where(OpsIncident.id == incident_id)
        )
        incident = result.scalar_one_or_none()
        if incident is None:
            return None
        incident.status = status
        if status in ("resolved", "closed") and incident.resolved_at is None:
            incident.resolved_at = datetime.now(UTC)
        await self.add_timeline(
            session,
            incident.id,
            event_type=status,
            message=message or f"Incident marked {status}",
            severity=incident.severity,
            actor=actor,
        )
        await session.commit()
        await session.refresh(incident)
        return incident

    async def resolve(
        self,
        session: AsyncSession,
        incident_id: Any,
        *,
        resolution: str,
        actor: str | None = None,
    ) -> OpsIncident | None:
        result = await session.execute(
            select(OpsIncident).where(OpsIncident.id == incident_id)
        )
        incident = result.scalar_one_or_none()
        if incident is None:
            return None
        incident.status = "resolved"
        incident.resolved_at = datetime.now(UTC)
        incident.resolution = resolution
        await self.add_timeline(
            session,
            incident.id,
            event_type="resolved",
            message=f"Incident resolved: {resolution[:300]}",
            actor=actor,
        )
        await session.commit()
        await session.refresh(incident)
        return incident

    async def list_incidents(
        self,
        session: AsyncSession,
        *,
        status: str | None = None,
        severity: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        stmt = select(OpsIncident).order_by(OpsIncident.started_at.desc())
        if status:
            stmt = stmt.where(OpsIncident.status == status)
        if severity:
            stmt = stmt.where(OpsIncident.severity == severity)
        stmt = stmt.offset(offset).limit(limit)
        result = await session.execute(stmt)
        return [self._to_dict(row) for row in result.scalars().all()]

    async def get(self, session: AsyncSession, incident_id: Any) -> dict[str, Any] | None:
        result = await session.execute(
            select(OpsIncident).where(OpsIncident.id == incident_id)
        )
        incident = result.scalar_one_or_none()
        return self._to_dict(incident) if incident else None

    async def get_timeline(
        self, session: AsyncSession, incident_id: Any
    ) -> list[dict[str, Any]]:
        result = await session.execute(
            select(OpsIncidentTimelineEntry)
            .where(OpsIncidentTimelineEntry.incident_id == incident_id)
            .order_by(OpsIncidentTimelineEntry.created_at)
        )
        return [
            {
                "id": str(entry.id),
                "event_type": entry.event_type,
                "message": entry.message,
                "severity": entry.severity,
                "actor": entry.actor,
                "created_at": entry.created_at,
                "data": entry.data,
            }
            for entry in result.scalars().all()
        ]

    @staticmethod
    def _to_dict(incident: OpsIncident) -> dict[str, Any]:
        return {
            "id": str(incident.id),
            "title": incident.title,
            "severity": incident.severity,
            "status": incident.status,
            "source": incident.source,
            "summary": incident.summary,
            "started_at": incident.started_at,
            "resolved_at": incident.resolved_at,
            "resolution": incident.resolution,
            "meta": incident.meta,
        }


_incident_service: IncidentService | None = None


def get_incident_service() -> IncidentService:
    global _incident_service
    if _incident_service is None:
        _incident_service = IncidentService()
    return _incident_service
