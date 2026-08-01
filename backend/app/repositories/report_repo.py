"""Report repository."""

from uuid import UUID

from sqlalchemy import func, select

from app.models.report import Report
from app.repositories.base import BaseRepository


class ReportRepository(BaseRepository[Report]):
    def __init__(self, session) -> None:
        super().__init__(session, Report)

    async def get_by_tower(self, tower_id: UUID, offset: int = 0, limit: int = 20) -> tuple[list[Report], int]:
        stmt = select(Report).where(Report.tower_id == tower_id).order_by(Report.generated_at.desc())
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await self.session.execute(count_stmt)).scalar_one()
        result = await self.session.execute(stmt.offset(offset).limit(limit))
        return list(result.scalars().all()), total

    async def get_by_type(self, report_type: str, offset: int = 0, limit: int = 20) -> tuple[list[Report], int]:
        stmt = select(Report).where(Report.type == report_type).order_by(Report.generated_at.desc())
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await self.session.execute(count_stmt)).scalar_one()
        result = await self.session.execute(stmt.offset(offset).limit(limit))
        return list(result.scalars().all()), total
