"""Digital Twin State repository."""

from uuid import UUID

from sqlalchemy import func, select

from app.models.digital_twin import DigitalTwinState
from app.repositories.base import BaseRepository


class DigitalTwinStateRepository(BaseRepository[DigitalTwinState]):
    def __init__(self, session) -> None:
        super().__init__(session, DigitalTwinState)

    async def get_latest(self, tower_id: UUID) -> DigitalTwinState | None:
        stmt = select(DigitalTwinState).where(DigitalTwinState.tower_id == tower_id).order_by(DigitalTwinState.version.desc()).limit(1)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_history(self, tower_id: UUID, offset: int = 0, limit: int = 20) -> tuple[list[DigitalTwinState], int]:
        stmt = select(DigitalTwinState).where(DigitalTwinState.tower_id == tower_id).order_by(DigitalTwinState.version.desc())
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await self.session.execute(count_stmt)).scalar_one()
        result = await self.session.execute(stmt.offset(offset).limit(limit))
        return list(result.scalars().all()), total
