import asyncio
import logging
from collections.abc import Callable
from enum import Enum
from typing import Any

logger = logging.getLogger(__name__)


class ShutdownPhase(str, Enum):
    PRE_SHUTDOWN = "pre_shutdown"
    STOP_HANDLERS = "stop_handlers"
    DRAIN_CONNECTIONS = "drain_connections"
    FLUSH_BUFFERS = "flush_buffers"
    CLEANUP_RESOURCES = "cleanup_resources"


class GracefulShutdown:
    def __init__(self, timeout: float = 30.0) -> None:
        self._timeout = timeout
        self._handlers: dict[ShutdownPhase, list[Callable[[], Any]]] = {
            phase: [] for phase in ShutdownPhase
        }
        self._is_shutting_down = False

    def register(self, phase: ShutdownPhase, handler: Callable[[], Any]) -> None:
        self._handlers[phase].append(handler)

    async def shutdown(self) -> None:
        if self._is_shutting_down:
            return
        self._is_shutting_down = True
        logger.info("Graceful shutdown initiated with %s timeout", self._timeout)

        for phase in ShutdownPhase:
            logger.info("Executing shutdown phase: %s", phase.value)
            for handler in self._handlers[phase]:
                try:
                    if asyncio.iscoroutinefunction(handler):
                        await asyncio.wait_for(handler(), timeout=self._timeout / 4)
                    else:
                        handler()
                except TimeoutError:
                    logger.error("Handler %s timed out during phase %s", handler.__name__, phase.value)
                except Exception:
                    logger.exception("Handler %s failed during phase %s", handler.__name__, phase.value)
        logger.info("Graceful shutdown complete")

    @property
    def is_shutting_down(self) -> bool:
        return self._is_shutting_down


_shutdown_handler: GracefulShutdown | None = None


def get_shutdown_handler() -> GracefulShutdown:
    global _shutdown_handler
    if _shutdown_handler is None:
        _shutdown_handler = GracefulShutdown()
    return _shutdown_handler
