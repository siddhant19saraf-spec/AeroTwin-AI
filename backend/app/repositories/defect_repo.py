"""Defect repository."""

from uuid import UUID

from sqlalchemy import func, select

from app.models.defect import Defect
from app.repositories.base import BaseRepository


class DefectRepository(BaseRepository[Defect]):
    def __init__(self, session) -> None:
        super().__init__(session, Defect)

    async def get_by_inspection(self, inspection_id: UUID, offset: int = 0, limit: int = 20) -> tuple[list[Defect], int]:
        stmt = select(Defect).where(Defect.inspection_id == inspection_id).order_by(Defect.created_at.desc())
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await self.session.execute(count_stmt)).scalar_one()
        result = await self.session.execute(stmt.offset(offset).limit(limit))
        return list(result.scalars().all()), total

    async def get_by_tower(self, tower_id: UUID, offset: int = 0, limit: int = 20) -> tuple[list[Defect], int]:
        stmt = select(Defect).where(Defect.tower_id == tower_id).order_by(Defect.created_at.desc())
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await self.session.execute(count_stmt)).scalar_one()
        result = await self.session.execute(stmt.offset(offset).limit(limit))
        return list(result.scalars().all()), total

    async def get_open_by_severity(self, severity: str, offset: int = 0, limit: int = 20) -> tuple[list[Defect], int]:
        stmt = select(Defect).where(Defect.severity == severity, Defect.status == "open").order_by(Defect.confidence_score.desc())
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await self.session.execute(count_stmt)).scalar_one()
        result = await self.session.execute(stmt.offset(offset).limit(limit))
        return list(result.scalars().all()), total
