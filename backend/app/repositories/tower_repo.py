"""Tower repository."""


from sqlalchemy import func, select

from app.models.tower import Tower
from app.repositories.base import BaseRepository


class TowerRepository(BaseRepository[Tower]):
    def __init__(self, session) -> None:
        super().__init__(session, Tower)

    async def get_by_region(self, region: str, offset: int = 0, limit: int = 20) -> tuple[list[Tower], int]:
        stmt = select(Tower).where(Tower.region == region, Tower.deleted_at.is_(None))
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await self.session.execute(count_stmt)).scalar_one()
        result = await self.session.execute(stmt.offset(offset).limit(limit))
        return list(result.scalars().all()), total

    async def get_active(self, offset: int = 0, limit: int = 20) -> tuple[list[Tower], int]:
        stmt = select(Tower).where(Tower.status == "active", Tower.deleted_at.is_(None))
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await self.session.execute(count_stmt)).scalar_one()
        result = await self.session.execute(stmt.offset(offset).limit(limit))
        return list(result.scalars().all()), total
