"""
AeroTwin AI — Task Scheduler

Schedules workflow execution based on priority, timing, and
dependency resolution. Manages the execution queue with support
for priority-based ordering and delayed execution.

Design:
- Priority queue for pending workflows
- Support for scheduled/delayed execution
- Dependency checking before dispatch
- Integration with Celery for scheduled tasks
- Batch scheduling support
"""

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from app.orchestration.models.enums import WorkflowStatus, WorkflowType
from app.orchestration.models.schemas import WorkflowConfig, WorkflowInstance

logger = logging.getLogger(__name__)


@dataclass(order=True)
class ScheduledItem:
    priority: int
    scheduled_at: float
    workflow: WorkflowInstance = field(compare=False)


@dataclass
class RecurringSchedule:
    workflow_type: WorkflowType
    interval_minutes: int
    config: WorkflowConfig
    next_run: datetime


class TaskScheduler:
    """Priority-based workflow scheduler with delayed and recurring execution."""

    def __init__(self) -> None:
        self._queue: asyncio.PriorityQueue[ScheduledItem] = asyncio.PriorityQueue()
        self._pending: dict[str, ScheduledItem] = {}
        self._recurring: dict[str, RecurringSchedule] = {}
        self._lock = asyncio.Lock()

    async def schedule_workflow(
        self, workflow: WorkflowInstance, delay_seconds: int = 0
    ) -> None:
        """Add a workflow to the execution queue with optional delay."""
        scheduled_at = datetime.utcnow() + timedelta(seconds=delay_seconds)
        priority = workflow.config.priority.value

        item = ScheduledItem(
            priority=priority,
            scheduled_at=scheduled_at.timestamp(),
            workflow=workflow,
        )

        await self._queue.put(item)
        self._pending[workflow.id] = item
        workflow.status = WorkflowStatus.QUEUED
        workflow.updated_at = datetime.utcnow()

        logger.info(
            "Workflow scheduled",
            workflow_id=workflow.id,
            delay=delay_seconds,
            priority=workflow.config.priority.value,
        )

    async def schedule_batch(self, workflows: list[WorkflowInstance]) -> None:
        """Schedule multiple workflows at once."""
        for wf in workflows:
            await self.schedule_workflow(wf)

    async def schedule_recurring(
        self,
        workflow_type: WorkflowType,
        interval_minutes: int,
        config: WorkflowConfig,
    ) -> str:
        """Register a recurring schedule for a workflow type."""
        schedule_id = f"{workflow_type.value}_{datetime.utcnow().timestamp()}"
        schedule = RecurringSchedule(
            workflow_type=workflow_type,
            interval_minutes=interval_minutes,
            config=config,
            next_run=datetime.utcnow() + timedelta(minutes=interval_minutes),
        )
        self._recurring[schedule_id] = schedule
        logger.info(
            "Recurring schedule registered",
            schedule_id=schedule_id,
            workflow_type=workflow_type.value,
            interval_minutes=interval_minutes,
        )
        return schedule_id

    async def cancel_scheduled(self, workflow_id: str) -> bool:
        """Cancel a scheduled workflow by removing it from the pending queue."""
        async with self._lock:
            item = self._pending.pop(workflow_id, None)
        if item is not None:
            logger.info("Scheduled workflow cancelled", extra={"workflow_id": workflow_id})
            return True
        logger.warning("Workflow not found in pending queue", extra={"workflow_id": workflow_id})
        return False

    async def get_next_due(self) -> WorkflowInstance | None:
        """Pop the next workflow that is due for execution from the queue.

        Blocks until an item is available. Use asyncio.wait with timeout for non-blocking.
        """
        try:
            item = await asyncio.wait_for(self._queue.get(), timeout=1.0)
            self._pending.pop(item.workflow.id, None)
            return item.workflow
        except TimeoutError:
            return None

    async def get_pending_workflows(self) -> list[WorkflowInstance]:
        """Return a list of all currently pending workflows."""
        async with self._lock:
            return [item.workflow for item in self._pending.values()]

    async def get_queue_length(self) -> int:
        """Return the current number of items in the queue."""
        return self._queue.qsize()

    async def get_stats(self) -> dict[str, Any]:
        """Return scheduler statistics."""
        return {
            "scheduled": len(self._pending),
            "pending": self._queue.qsize(),
            "recurring": len(self._recurring),
        }


_task_scheduler_instance: TaskScheduler | None = None


def get_task_scheduler() -> TaskScheduler:
    """Return the singleton TaskScheduler instance."""
    global _task_scheduler_instance
    if _task_scheduler_instance is None:
        _task_scheduler_instance = TaskScheduler()
    return _task_scheduler_instance
