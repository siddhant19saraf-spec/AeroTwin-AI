"""Executive repositories — scheduled reports and export jobs."""

import uuid
from collections.abc import Sequence

from sqlalchemy import select

from app.models.executive import ReportExport, ScheduledReport
from app.repositories.base import BaseRepository


class ScheduledReportRepository(BaseRepository[ScheduledReport]):
    """CRUD + due-schedule queries for recurring reports."""

    def __init__(self, session) -> None:
        super().__init__(session, ScheduledReport)

    async def list_due(self, now, limit: int = 50) -> Sequence[ScheduledReport]:
        """Return enabled schedules whose next_run_at has passed."""
        stmt = (
            select(ScheduledReport)
            .where(ScheduledReport.enabled.is_(True))
            .where(ScheduledReport.next_run_at <= now)
            .order_by(ScheduledReport.next_run_at.asc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()


class ReportExportRepository(BaseRepository[ReportExport]):
    """CRUD for async export jobs."""

    def __init__(self, session) -> None:
        super().__init__(session, ReportExport)

    async def mark_running(self, export_id: uuid.UUID) -> ReportExport | None:
        return await self.update(export_id, status="running")

    async def mark_completed(
        self, export_id: uuid.UUID, file_path: str, file_size_bytes: int
    ) -> ReportExport | None:
        return await self.update(
            export_id,
            status="completed",
            file_path=file_path,
            file_size_bytes=file_size_bytes,
            error=None,
        )

    async def mark_failed(self, export_id: uuid.UUID, error: str) -> ReportExport | None:
        return await self.update(export_id, status="failed", error=error)
