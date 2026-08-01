"""Mission repository."""

from uuid import UUID

from sqlalchemy import func, select

from app.models.mission import Mission
from app.repositories.base import BaseRepository


class MissionRepository(BaseRepository[Mission]):
    def __init__(self, session) -> None:
        super().__init__(session, Mission)

    async def get_by_tower(self, tower_id: UUID, offset: int = 0, limit: int = 20) -> tuple[list[Mission], int]:
        stmt = select(Mission).where(Mission.tower_id == tower_id).order_by(Mission.created_at.desc())
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await self.session.execute(count_stmt)).scalar_one()
        result = await self.session.execute(stmt.offset(offset).limit(limit))
        return list(result.scalars().all()), total

    async def get_by_status(self, status: str, offset: int = 0, limit: int = 20) -> tuple[list[Mission], int]:
        stmt = select(Mission).where(Mission.status == status).order_by(Mission.created_at.desc())
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await self.session.execute(count_stmt)).scalar_one()
        result = await self.session.execute(stmt.offset(offset).limit(limit))
        return list(result.scalars().all()), total
