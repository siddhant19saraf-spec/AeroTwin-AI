"""Notification repository."""

from datetime import UTC
from uuid import UUID

from sqlalchemy import func, select, update

from app.models.notification import Notification
from app.repositories.base import BaseRepository


class NotificationRepository(BaseRepository[Notification]):
    def __init__(self, session) -> None:
        super().__init__(session, Notification)

    async def get_by_user(self, user_id: UUID, offset: int = 0, limit: int = 20) -> tuple[list[Notification], int]:
        stmt = select(Notification).where(Notification.user_id == user_id).order_by(Notification.created_at.desc())
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await self.session.execute(count_stmt)).scalar_one()
        result = await self.session.execute(stmt.offset(offset).limit(limit))
        return list(result.scalars().all()), total

    async def get_unread_by_user(self, user_id: UUID, offset: int = 0, limit: int = 20) -> tuple[list[Notification], int]:
        stmt = select(Notification).where(Notification.user_id == user_id, Notification.is_read.is_(False)).order_by(Notification.created_at.desc())
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await self.session.execute(count_stmt)).scalar_one()
        result = await self.session.execute(stmt.offset(offset).limit(limit))
        return list(result.scalars().all()), total

    async def mark_as_read(self, notification_id: UUID) -> None:
        from datetime import datetime
        stmt = update(Notification).where(Notification.id == notification_id).values(is_read=True, read_at=datetime.now(UTC))
        await self.session.execute(stmt)

    async def mark_all_as_read(self, user_id: UUID) -> int:
        from datetime import datetime
        stmt = (update(Notification).where(Notification.user_id == user_id, Notification.is_read.is_(False))
                .values(is_read=True, read_at=datetime.now(UTC)))
        result = await self.session.execute(stmt)
        return result.rowcount

    async def unread_count(self, user_id: UUID) -> int:
        stmt = select(func.count()).select_from(Notification).where(Notification.user_id == user_id, Notification.is_read.is_(False))
        result = await self.session.execute(stmt)
        return result.scalar_one()
