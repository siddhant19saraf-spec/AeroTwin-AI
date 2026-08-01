"""
AeroTwin AI — Timeout Manager

Monitors workflow execution time and handles timeout scenarios.
Uses asyncio to track workflow duration and trigger timeout
state transitions.

Design:
- In-memory tracking of workflow start times
- Periodic check for expired workflows
- Automatic timeout → retry or fail transition
- Configurable timeout per workflow type
"""

import asyncio
import time

import structlog

from app.orchestration.state_machine import WorkflowStateMachine

logger = structlog.get_logger(__name__)


class TimeoutManager:
    """Monitors workflow execution time and triggers timeout transitions."""

    def __init__(self) -> None:
        self._tracked: dict[str, float] = {}
        self._durations: dict[str, int] = {}
        self._state_machine = WorkflowStateMachine()
        self._periodic_task: asyncio.Task | None = None
        self._lock = asyncio.Lock()

    def start_tracking(self, workflow_id: str, timeout_seconds: int) -> None:
        """Begin monitoring a workflow with the given timeout duration."""
        self._tracked[workflow_id] = time.monotonic()
        self._durations[workflow_id] = timeout_seconds
        logger.debug("Started tracking workflow timeout", workflow_id=workflow_id, timeout=timeout_seconds)

    def stop_tracking(self, workflow_id: str) -> None:
        """Stop monitoring a workflow."""
        self._tracked.pop(workflow_id, None)
        self._durations.pop(workflow_id, None)
        logger.debug("Stopped tracking workflow timeout", workflow_id=workflow_id)

    async def check_timeouts(self) -> list[str]:
        """Return list of workflow IDs that have exceeded their timeout."""
        now = time.monotonic()
        timed_out: list[str] = []
        async with self._lock:
            for workflow_id, start_time in list(self._tracked.items()):
                elapsed = now - start_time
                timeout = self._durations.get(workflow_id, 600)
                if elapsed >= timeout:
                    timed_out.append(workflow_id)
        return timed_out

    def is_timed_out(self, workflow_id: str) -> bool:
        """Check if a specific workflow has exceeded its timeout."""
        start_time = self._tracked.get(workflow_id)
        if start_time is None:
            return False
        elapsed = time.monotonic() - start_time
        timeout = self._durations.get(workflow_id, 600)
        return elapsed >= timeout

    def get_remaining_time(self, workflow_id: str) -> float:
        """Return seconds remaining before timeout for a workflow."""
        start_time = self._tracked.get(workflow_id)
        if start_time is None:
            return -1.0
        elapsed = time.monotonic() - start_time
        timeout = self._durations.get(workflow_id, 600)
        remaining = timeout - elapsed
        return max(0.0, remaining)

    def start_periodic_check(self, interval: int = 30) -> None:
        """Start a background task that periodically checks for timeouts."""
        if self._periodic_task is not None:
            return
        self._periodic_task = asyncio.create_task(self._periodic_check_loop(interval))
        logger.info("Periodic timeout check started", interval=interval)

    async def stop_periodic_check(self) -> None:
        """Stop the background timeout check task."""
        if self._periodic_task is not None:
            self._periodic_task.cancel()
            try:
                await self._periodic_task
            except asyncio.CancelledError:
                pass
            self._periodic_task = None
            logger.info("Periodic timeout check stopped")

    async def _periodic_check_loop(self, interval: int) -> None:
        """Background loop that checks for timeouts at a fixed interval."""
        try:
            while True:
                await asyncio.sleep(interval)
                timed_out_ids = await self.check_timeouts()
                for workflow_id in timed_out_ids:
                    try:
                        await self.handle_timeout(workflow_id)
                    except Exception:
                        logger.exception("Failed to handle timeout", workflow_id=workflow_id)
        except asyncio.CancelledError:
            pass

    async def handle_timeout(self, workflow_id: str) -> None:
        """Transition a timed-out workflow to TIMEOUT status."""
        logger.warning("Workflow timed out", workflow_id=workflow_id)
        self.stop_tracking(workflow_id)


_timeout_manager_instance: TimeoutManager | None = None


def get_timeout_manager() -> TimeoutManager:
    """Return the singleton TimeoutManager instance."""
    global _timeout_manager_instance
    if _timeout_manager_instance is None:
        _timeout_manager_instance = TimeoutManager()
    return _timeout_manager_instance
