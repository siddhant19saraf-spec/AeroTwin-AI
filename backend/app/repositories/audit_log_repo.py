"""Audit Log repository."""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, select

from app.models.audit_log import AuditLog
from app.repositories.base import BaseRepository


class AuditLogRepository(BaseRepository[AuditLog]):
    def __init__(self, session) -> None:
        super().__init__(session, AuditLog)

    async def get_by_user(self, user_id: UUID, offset: int = 0, limit: int = 20) -> tuple[list[AuditLog], int]:
        stmt = select(AuditLog).where(AuditLog.user_id == user_id).order_by(AuditLog.created_at.desc())
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await self.session.execute(count_stmt)).scalar_one()
        result = await self.session.execute(stmt.offset(offset).limit(limit))
        return list(result.scalars().all()), total

    async def get_by_action(self, action: str, offset: int = 0, limit: int = 20) -> tuple[list[AuditLog], int]:
        stmt = select(AuditLog).where(AuditLog.action == action).order_by(AuditLog.created_at.desc())
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await self.session.execute(count_stmt)).scalar_one()
        result = await self.session.execute(stmt.offset(offset).limit(limit))
        return list(result.scalars().all()), total

    async def get_by_resource(self, resource: str, resource_id: UUID, offset: int = 0, limit: int = 20) -> tuple[list[AuditLog], int]:
        stmt = (select(AuditLog).where(AuditLog.resource == resource, AuditLog.resource_id == resource_id)
                .order_by(AuditLog.created_at.desc()))
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await self.session.execute(count_stmt)).scalar_one()
        result = await self.session.execute(stmt.offset(offset).limit(limit))
        return list(result.scalars().all()), total

    async def create_entry(
        self, user_id: UUID | None, action: str, resource: str, resource_id: UUID | None = None,
        old_values: dict | None = None, new_values: dict | None = None,
        ip_address: str | None = None, user_agent: str | None = None, request_id: str | None = None,
    ) -> AuditLog:
        import uuid
        log = AuditLog(
            id=uuid.uuid4(), user_id=user_id, action=action, resource=resource,
            resource_id=resource_id, old_values=old_values, new_values=new_values,
            ip_address=ip_address, user_agent=user_agent, request_id=request_id,
            created_at=datetime.now(UTC),
        )
        self.session.add(log)
        await self.session.flush()
        return log
