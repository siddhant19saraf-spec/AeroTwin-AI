"""Inspection repository."""

from uuid import UUID

from sqlalchemy import func, select

from app.models.inspection import Inspection
from app.repositories.base import BaseRepository


class InspectionRepository(BaseRepository[Inspection]):
    def __init__(self, session) -> None:
        super().__init__(session, Inspection)

    async def get_by_tower(self, tower_id: UUID, offset: int = 0, limit: int = 20) -> tuple[list[Inspection], int]:
        stmt = select(Inspection).where(Inspection.tower_id == tower_id).order_by(Inspection.created_at.desc())
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await self.session.execute(count_stmt)).scalar_one()
        result = await self.session.execute(stmt.offset(offset).limit(limit))
        return list(result.scalars().all()), total

    async def get_by_mission(self, mission_id: UUID, offset: int = 0, limit: int = 20) -> tuple[list[Inspection], int]:
        stmt = select(Inspection).where(Inspection.mission_id == mission_id).order_by(Inspection.created_at.desc())
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await self.session.execute(count_stmt)).scalar_one()
        result = await self.session.execute(stmt.offset(offset).limit(limit))
        return list(result.scalars().all()), total

    async def get_pending_review(self, offset: int = 0, limit: int = 20) -> tuple[list[Inspection], int]:
        stmt = select(Inspection).where(Inspection.human_reviewed.is_(False)).order_by(Inspection.created_at.asc())
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await self.session.execute(count_stmt)).scalar_one()
        result = await self.session.execute(stmt.offset(offset).limit(limit))
        return list(result.scalars().all()), total
