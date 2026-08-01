"""
AeroTwin AI — Database Engine Configuration

Manages async SQLAlchemy engine lifecycle with connection pooling,
health checks, and retry logic. Provides the session factory used
by FastAPI dependency injection.

Design decisions:
- Lazy engine creation via create_engine_pool() — called during lifespan,
  not at module import time. Enables clean test isolation.
- pool_pre_ping=True verifies connections before use, preventing stale
  connection errors after idle periods.
- Exponential backoff for database connectivity during startup.
- Session factory configured with expire_on_commit=False to allow
  accessing object attributes after session close.
"""

import asyncio

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import Settings

_engine: AsyncEngine | None = None
_async_session_maker: async_sessionmaker[AsyncSession] | None = None


def create_engine_pool(settings: Settings) -> None:
    """Create the database engine and session factory.

    Must be called during application startup after configuration is loaded.

    Args:
        settings: Application settings with database configuration.
    """
    global _engine, _async_session_maker

    is_sqlite = settings.database_url.startswith("sqlite")

    if is_sqlite:
        # SQLite uses a NullPool by default and does not accept Postgres
        # pool arguments. This enables Docker-free local development.
        _engine = create_async_engine(
            settings.database_url,
            echo=settings.database_echo,
        )
    else:
        _engine = create_async_engine(
            settings.database_url,
            pool_size=settings.database_pool_size,
            max_overflow=settings.database_max_overflow,
            pool_timeout=settings.database_pool_timeout,
            pool_recycle=settings.database_pool_recycle,
            pool_pre_ping=True,
            echo=settings.database_echo,
            connect_args={
                "command_timeout": 30,
                "ssl": "require" if settings.is_production else "disable",
            },
        )

    _async_session_maker = async_sessionmaker(
        bind=_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )


async def dispose_engine() -> None:
    """Dispose of the database engine and connection pool.

    Must be called during application shutdown to release database resources.
    """
    global _engine, _async_session_maker
    if _engine is not None:
        await _engine.dispose()
        _engine = None
        _async_session_maker = None


async def verify_database_connection(retries: int = 3, delay: float = 1.0) -> bool:
    """Verify database connectivity with retry logic.

    Args:
        retries: Number of connection attempts before failing.
        delay: Initial delay in seconds between retries (doubles each attempt).

    Returns:
        True if database is reachable.

    Raises:
        ConnectionError: If all retry attempts fail.
    """
    if _engine is None:
        raise RuntimeError("Database engine not initialized. Call create_engine_pool() first.")

    last_error: Exception | None = None
    current_delay = delay

    for attempt in range(1, retries + 1):
        try:
            async with _engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
            return True
        except Exception as exc:
            last_error = exc
            if attempt < retries:
                await asyncio.sleep(current_delay)
                current_delay *= 2

    raise ConnectionError(
        f"Database unreachable after {retries} attempts: {last_error}"
    ) from last_error


def get_engine() -> AsyncEngine:
    """Return the global database engine instance.

    Raises:
        RuntimeError: If engine has not been initialized.
    """
    if _engine is None:
        raise RuntimeError("Database engine not initialized.")
    return _engine


async def async_session_factory() -> AsyncSession:
    """Create a new async database session.

    Returns:
        AsyncSession instance bound to the global engine.

    Raises:
        RuntimeError: If session factory has not been initialized.
    """
    if _async_session_maker is None:
        raise RuntimeError("Database session factory not initialized.")
    return _async_session_maker()
