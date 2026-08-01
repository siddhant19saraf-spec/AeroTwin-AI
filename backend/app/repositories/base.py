"""
AeroTwin AI — Generic Base Repository

Provides CRUD operations for any SQLAlchemy model.
Follows the Repository pattern to abstract database access.
All repositories should inherit from this base class.
"""

import uuid
from collections.abc import Sequence
from typing import Generic, TypeVar

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.base import Base

ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):
    """Generic repository with common database operations."""

    def __init__(self, session: AsyncSession, model: type[ModelType]) -> None:
        self.session = session
        self.model = model

    async def get(self, id: uuid.UUID) -> ModelType | None:
        """Retrieve a single record by UUID primary key."""
        stmt = select(self.model).where(self.model.id == id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list(
        self,
        offset: int = 0,
        limit: int = 20,
        order_by: str = "created_at",
        order: str = "desc",
        **filters,
    ) -> tuple[Sequence[ModelType], int]:
        """List records with pagination, sorting, and optional field filters."""
        stmt = select(self.model)

        for field, value in filters.items():
            if hasattr(self.model, field) and value is not None:
                stmt = stmt.where(getattr(self.model, field) == value)

        count_stmt = select(func.count()).select_from(stmt.subquery())
        total_result = await self.session.execute(count_stmt)
        total = total_result.scalar_one()

        if hasattr(self.model, order_by):
            order_column = getattr(self.model, order_by)
        elif hasattr(self.model, "created_at"):
            order_column = self.model.created_at
        else:
            order_column = list(self.model.__table__.columns)[0]
        order_col = order_column.desc() if order == "desc" else order_column.asc()
        stmt = stmt.order_by(order_col).offset(offset).limit(limit)

        result = await self.session.execute(stmt)
        items = result.scalars().all()

        return items, total

    async def create(self, **kwargs) -> ModelType:
        """Create and return a new record."""
        instance = self.model(**kwargs)
        self.session.add(instance)
        await self.session.flush()
        await self.session.refresh(instance)
        return instance

    async def update(self, id: uuid.UUID, **kwargs) -> ModelType | None:
        """Update an existing record by UUID primary key."""
        instance = await self.get(id)
        if instance is None:
            return None
        for key, value in kwargs.items():
            if hasattr(instance, key) and value is not None:
                setattr(instance, key, value)
        await self.session.flush()
        await self.session.refresh(instance)
        return instance

    async def delete(self, id: uuid.UUID, soft: bool = True) -> bool:
        """Delete a record by UUID primary key. Supports soft-delete."""
        instance = await self.get(id)
        if instance is None:
            return False
        if soft and hasattr(instance, "soft_delete"):
            instance.soft_delete()
        else:
            await self.session.delete(instance)
        await self.session.flush()
        return True

    async def exists(self, id: uuid.UUID) -> bool:
        """Check if a record exists by UUID primary key."""
        stmt = select(func.count()).select_from(self.model).where(self.model.id == id)
        result = await self.session.execute(stmt)
        return result.scalar_one() > 0
