"""
AeroTwin AI — FastAPI Dependency Injection

Provides reusable FastAPI dependencies for database sessions,
authentication, authorization, and other cross-cutting concerns.
"""

from collections.abc import AsyncGenerator

from fastapi import Header
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import async_session_factory


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Provide an async database session for the request lifespan."""
    session = await async_session_factory()
    async with session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def get_request_id(x_request_id: str | None = Header(default=None)) -> str | None:
    """Extract the request ID from the X-Request-ID header if present."""
    return x_request_id


class PaginationParams:
    """Reusable pagination query parameters."""

    def __init__(
        self,
        page: int = 1,
        size: int = 20,
        sort: str = "created_at",
        order: str = "desc",
    ) -> None:
        self.page = max(1, page)
        self.size = min(100, max(1, size))
        self.sort = sort
        self.offset = (self.page - 1) * self.size
        self.order = order if order in ("asc", "desc") else "desc"
