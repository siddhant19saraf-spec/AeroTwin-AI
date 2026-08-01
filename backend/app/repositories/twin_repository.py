"""Enhanced twin repository — version management, compare, sync log, health history."""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.digital_twin import DigitalTwinState
from app.models.twin_events import TwinHealthRecord, TwinSyncLog, TwinTimelineEvent
from app.repositories.base import BaseRepository


class TwinStateRepository(BaseRepository[DigitalTwinState]):
    """Repository for twin state with version management."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, DigitalTwinState)

    async def get_latest(self, tower_id: UUID) -> DigitalTwinState | None:
        stmt = (
            select(DigitalTwinState)
            .where(DigitalTwinState.tower_id == tower_id)
            .order_by(DigitalTwinState.version.desc())
            .limit(1)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_history(
        self, tower_id: UUID, offset: int = 0, limit: int = 20
    ) -> tuple[list[DigitalTwinState], int]:
        stmt = (
            select(DigitalTwinState)
            .where(DigitalTwinState.tower_id == tower_id)
            .order_by(DigitalTwinState.version.desc())
        )
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await self.session.execute(count_stmt)).scalar_one()
        result = await self.session.execute(stmt.offset(offset).limit(limit))
        return list(result.scalars().all()), total

    async def get_version(
        self, tower_id: UUID, version: int
    ) -> DigitalTwinState | None:
        stmt = (
            select(DigitalTwinState)
            .where(DigitalTwinState.tower_id == tower_id)
            .where(DigitalTwinState.version == version)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_snapshot(
        self,
        tower_id: UUID,
        snapshot: dict,
        health_score: float | None = None,
        risk_score: float | None = None,
        risk_level: str | None = None,
        component_scores: dict | None = None,
        delta: dict | None = None,
        created_by_agent: str | None = None,
    ) -> DigitalTwinState:
        latest = await self.get_latest(tower_id)
        next_version = (latest.version + 1) if latest else 1
        return await self.create(
            tower_id=tower_id,
            version=next_version,
            snapshot=snapshot,
            delta=delta,
            health_score=health_score,
            component_scores=component_scores,
            risk_level=risk_level,
            risk_score=risk_score,
            created_by_agent=created_by_agent or "system",
            created_at=datetime.now(UTC),
        )

    async def compare_versions(
        self, tower_id: UUID, from_version: int, to_version: int
    ) -> dict:
        v1 = await self.get_version(tower_id, from_version)
        v2 = await self.get_version(tower_id, to_version)
        if not v1 or not v2:
            return {"error": "One or both versions not found"}
        v1_snap = v1.snapshot or {}
        v2_snap = v2.snapshot or {}
        changed_keys = set(v2_snap.keys()) ^ set(v1_snap.keys())
        changed_values = {
            k: {"from": v1_snap.get(k), "to": v2_snap.get(k)}
            for k in v1_snap if k in v2_snap and v1_snap[k] != v2_snap[k]
        }
        return {
            "tower_id": str(tower_id),
            "from_version": from_version,
            "to_version": to_version,
            "health_change": (
                (v2.health_score or 0) - (v1.health_score or 0)
                if v2.health_score is not None and v1.health_score is not None
                else None
            ),
            "risk_change": (
                (v2.risk_score or 0) - (v1.risk_score or 0)
                if v2.risk_score is not None and v1.risk_score is not None
                else None
            ),
            "added_keys": list(changed_keys),
            "changed_values": changed_values,
            "summary": (
                f"Health: {v1.health_score or 'N/A'} → {v2.health_score or 'N/A'}, "
                f"Risk: {v1.risk_level or 'N/A'} → {v2.risk_level or 'N/A'}"
            ),
        }


class TwinTimelineRepository(BaseRepository[TwinTimelineEvent]):
    """DB-backed timeline event repository."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, TwinTimelineEvent)

    async def get_timeline(
        self,
        tower_id: UUID,
        event_types: list[str] | None = None,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[list[TwinTimelineEvent], int]:
        stmt = (
            select(TwinTimelineEvent)
            .where(TwinTimelineEvent.tower_id == tower_id)
            .order_by(TwinTimelineEvent.event_timestamp.desc())
        )
        if event_types:
            stmt = stmt.where(TwinTimelineEvent.event_type.in_(event_types))
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await self.session.execute(count_stmt)).scalar_one()
        result = await self.session.execute(stmt.offset(offset).limit(limit))
        return list(result.scalars().all()), total


class TwinHealthRecordRepository(BaseRepository[TwinHealthRecord]):
    """Health score history repository."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, TwinHealthRecord)

    async def get_trend(
        self, tower_id: UUID, limit: int = 10
    ) -> list[TwinHealthRecord]:
        stmt = (
            select(TwinHealthRecord)
            .where(TwinHealthRecord.tower_id == tower_id)
            .order_by(TwinHealthRecord.recorded_at.desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())


class TwinSyncLogRepository(BaseRepository[TwinSyncLog]):
    """Sync log repository."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, TwinSyncLog)

    async def get_logs(
        self, tower_id: UUID, offset: int = 0, limit: int = 20
    ) -> tuple[list[TwinSyncLog], int]:
        stmt = (
            select(TwinSyncLog)
            .where(TwinSyncLog.tower_id == tower_id)
            .order_by(TwinSyncLog.created_at.desc())
        )
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await self.session.execute(count_stmt)).scalar_one()
        result = await self.session.execute(stmt.offset(offset).limit(limit))
        return list(result.scalars().all()), total
