"""Background persistence for observability records (logs, spans).

All writes flow through a swappable session factory so that:
- Production uses the application async engine pool.
- Tests monkeypatch ``async_session_factory`` to an in-memory engine.

Persistence is best-effort: any failure is logged at debug level and never
propagates, so observability can never take the platform down.
"""

from typing import Any

import structlog

logger = structlog.get_logger(__name__)

_async_session_factory: Any = None


def configure_session_factory(factory: Any) -> None:
    """Point background persistence at an async_sessionmaker factory."""
    global _async_session_factory
    _async_session_factory = factory


def get_persist_session_factory() -> Any:
    """Return the configured factory, falling back to app.database."""
    if _async_session_factory is None:
        from app.database import async_session_factory

        return async_session_factory
    return _async_session_factory


async def persist_batch(
    operation: str,
    writer: Any,
) -> None:
    """Persist a batch of records through the configured session factory.

    Args:
        operation: name used for retry tracking / log lines.
        writer: async callable receiving the session (creates rows, flushes).
    """
    try:
        factory = get_persist_session_factory()
        session = await factory()
        async with session:
            await writer(session)
    except Exception as exc:  # pragma: no cover - best-effort path
        logger.debug("ops_persist_failed", operation=operation, error=str(exc))
