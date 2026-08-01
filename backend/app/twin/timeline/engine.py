"""Timeline Engine — builds and queries event histories for digital twins.

Supports inspection, maintenance, defect, weather, health, and risk timelines.
Events are stored in-memory (backed by DB via repository in production).
"""

from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID, uuid4

from app.twin.config import get_twin_settings
from app.twin.models.enums import SyncEventType


@dataclass
class TimelineEvent:
    id: str = field(default_factory=lambda: str(uuid4()))
    tower_id: UUID | None = None
    event_type: SyncEventType | None = None
    timestamp: datetime = field(default_factory=datetime.utcnow)
    description: str = ""
    severity: str | None = None
    actor: str | None = None
    details: dict | None = None
    related_entity_id: str | None = None
    related_entity_type: str | None = None
    version: int | None = None


@dataclass
class TimelineInput:
    tower_id: UUID
    event_type: SyncEventType
    description: str = ""
    severity: str | None = None
    actor: str | None = None
    details: dict | None = None
    related_entity_id: str | None = None
    related_entity_type: str | None = None
    version: int | None = None


class TimelineEngine:
    """Builds and queries digital twin event timelines.

    In production, events are persisted to the database. For testing
    and development, an in-memory store is used.
    """

    def __init__(self) -> None:
        self._settings = get_twin_settings()
        self._events: list[TimelineEvent] = []

    async def record_event(self, inp: TimelineInput) -> TimelineEvent:
        event = TimelineEvent(
            tower_id=inp.tower_id,
            event_type=inp.event_type,
            description=inp.description,
            severity=inp.severity,
            actor=inp.actor,
            details=inp.details,
            related_entity_id=inp.related_entity_id,
            related_entity_type=inp.related_entity_type,
            version=inp.version,
        )
        self._events.append(event)
        return event

    async def get_timeline(
        self,
        tower_id: UUID,
        event_types: list[SyncEventType] | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[TimelineEvent], int]:
        filtered = [e for e in self._events if e.tower_id == tower_id]
        if event_types:
            filtered = [e for e in filtered if e.event_type in event_types]
        filtered.sort(key=lambda e: e.timestamp, reverse=True)
        total = len(filtered)
        page = filtered[offset:offset + limit]
        return page, total

    async def get_inspection_timeline(
        self, tower_id: UUID, limit: int = 20,
    ) -> tuple[list[TimelineEvent], int]:
        return await self.get_timeline(
            tower_id,
            event_types=[SyncEventType.inspection_completed, SyncEventType.defect_detected],
            limit=limit,
        )

    async def get_maintenance_timeline(
        self, tower_id: UUID, limit: int = 20,
    ) -> tuple[list[TimelineEvent], int]:
        return await self.get_timeline(
            tower_id,
            event_types=[SyncEventType.maintenance_completed, SyncEventType.maintenance_scheduled],
            limit=limit,
        )

    async def get_health_timeline(
        self, tower_id: UUID, limit: int = 20,
    ) -> tuple[list[TimelineEvent], int]:
        return await self.get_timeline(
            tower_id,
            event_types=[SyncEventType.health_recalculated, SyncEventType.risk_recalculated],
            limit=limit,
        )

    async def get_health_trend(
        self,
        tower_id: UUID,
        limit: int = 10,
    ) -> list[dict]:
        events, _ = await self.get_timeline(
            tower_id,
            event_types=[SyncEventType.health_recalculated],
            limit=limit,
        )
        return [
            {
                "timestamp": e.timestamp.isoformat(),
                "health_score": (e.details or {}).get("health_score"),
                "status": (e.details or {}).get("status"),
            }
            for e in reversed(events)
        ]

    async def get_risk_trend(
        self,
        tower_id: UUID,
        limit: int = 10,
    ) -> list[dict]:
        events, _ = await self.get_timeline(
            tower_id,
            event_types=[SyncEventType.risk_recalculated],
            limit=limit,
        )
        return [
            {
                "timestamp": e.timestamp.isoformat(),
                "risk_score": (e.details or {}).get("risk_score"),
                "risk_level": (e.details or {}).get("risk_level"),
            }
            for e in reversed(events)
        ]

    async def clear(self) -> None:
        self._events.clear()
