"""Maintenance Prediction repository."""

from uuid import UUID

from sqlalchemy import func, select

from app.models.maintenance import MaintenancePrediction
from app.repositories.base import BaseRepository


class MaintenancePredictionRepository(BaseRepository[MaintenancePrediction]):
    def __init__(self, session) -> None:
        super().__init__(session, MaintenancePrediction)

    async def get_latest_by_tower(self, tower_id: UUID) -> list[MaintenancePrediction]:
        stmt = (select(MaintenancePrediction).where(MaintenancePrediction.tower_id == tower_id)
                .order_by(MaintenancePrediction.generated_at.desc()))
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_high_risk(self, threshold: float = 70.0, offset: int = 0, limit: int = 20) -> tuple[list[MaintenancePrediction], int]:
        stmt = select(MaintenancePrediction).where(MaintenancePrediction.risk_score >= threshold).order_by(MaintenancePrediction.risk_score.desc())
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await self.session.execute(count_stmt)).scalar_one()
        result = await self.session.execute(stmt.offset(offset).limit(limit))
        return list(result.scalars().all()), total
