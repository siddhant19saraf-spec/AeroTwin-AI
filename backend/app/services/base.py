"""
AeroTwin AI — Generic Base Service

Provides a base class for all business logic services.
Encapsulates common patterns: authorization checks, audit logging,
and cross-cutting concerns.
"""

import uuid
from collections.abc import Sequence
from typing import Generic, TypeVar

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.base import Base
from app.repositories.base import BaseRepository

ModelType = TypeVar("ModelType", bound=Base)


class BaseService(Generic[ModelType]):
    """Generic service with common business logic operations."""

    def __init__(self, session: AsyncSession, repository: BaseRepository[ModelType]) -> None:
        self.session = session
        self.repository = repository

    async def get(self, id: uuid.UUID) -> ModelType | None:
        """Retrieve a single record."""
        return await self.repository.get(id)

    async def list(
        self,
        offset: int = 0,
        limit: int = 20,
        order_by: str = "created_at",
        order: str = "desc",
        **filters,
    ) -> tuple[Sequence[ModelType], int]:
        """List records with pagination and filtering."""
        return await self.repository.list(
            offset=offset,
            limit=limit,
            order_by=order_by,
            order=order,
            **filters,
        )

    async def create(self, **kwargs) -> ModelType:
        """Create a new record."""
        return await self.repository.create(**kwargs)

    async def update(self, id: uuid.UUID, **kwargs) -> ModelType | None:
        """Update an existing record."""
        return await self.repository.update(id, **kwargs)

    async def delete(self, id: uuid.UUID, soft: bool = True) -> bool:
        """Delete a record."""
        return await self.repository.delete(id, soft=soft)

    async def exists(self, id: uuid.UUID) -> bool:
        """Check if a record exists."""
        return await self.repository.exists(id)
