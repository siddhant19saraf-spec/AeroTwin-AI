"""Task queue — priority scheduling, retries, and timeouts for agent tasks."""

import asyncio
import heapq
import uuid
from collections.abc import Callable, Coroutine
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any


class TaskPriority(int, Enum):
    """Priority levels for task scheduling."""
    LOW = 0
    MEDIUM = 1
    HIGH = 2
    CRITICAL = 3


class TaskStatus(str, Enum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"
    cancelled = "cancelled"
    timed_out = "timed_out"


@dataclass
class AgentTask:
    """A unit of work assigned to an agent."""

    id: str
    agent_name: str
    action: str
    args: dict = field(default_factory=dict)
    priority: TaskPriority = TaskPriority.MEDIUM
    status: TaskStatus = TaskStatus.pending
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    started_at: datetime | None = None
    completed_at: datetime | None = None
    timeout_seconds: float = 300.0
    max_retries: int = 2
    retry_count: int = 0
    last_error: str | None = None
    result: Any = None
    workflow_id: str | None = None

    @property
    def duration_ms(self) -> float | None:
        if self.started_at is None or self.completed_at is None:
            return None
        return (self.completed_at - self.started_at).total_seconds() * 1000

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "agent_name": self.agent_name,
            "action": self.action,
            "priority": self.priority.name.lower(),
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "timeout_seconds": self.timeout_seconds,
            "max_retries": self.max_retries,
            "retry_count": self.retry_count,
            "last_error": self.last_error,
            "workflow_id": self.workflow_id,
            "duration_ms": self.duration_ms,
        }


class TaskQueue:
    """Priority-based async task queue with retry and timeout support.

    Tasks are executed in priority order (critical first). Each task can
    be retried on failure with exponential backoff and has a hard timeout.
    """

    def __init__(self, worker_count: int = 4) -> None:
        self._heap: list[tuple[int, float, AgentTask]] = []
        self._counter = 0
        self._tasks: dict[str, AgentTask] = {}
        self._handlers: dict[str, Callable[..., Coroutine]] = {}
        self._running: bool = False
        self._worker_count = worker_count
        self._workers: list[asyncio.Task] = []
        self._condition = asyncio.Condition()

    async def start(self) -> None:
        """Start worker coroutines processing the queue."""
        if self._running:
            return
        self._running = True
        self._workers = [
            asyncio.create_task(self._worker_loop(i), name=f"task-worker-{i}")
            for i in range(self._worker_count)
        ]

    async def stop(self) -> None:
        """Stop workers and cancel pending tasks."""
        self._running = False
        for w in self._workers:
            w.cancel()
        for w in self._workers:
            try:
                await w
            except asyncio.CancelledError:
                pass
        self._workers.clear()

    def register_handler(self, agent_name: str, handler: Callable[..., Coroutine]) -> None:
        """Register an async handler for a given agent name."""
        self._handlers[agent_name] = handler

    def enqueue(
        self,
        agent_name: str,
        action: str,
        args: dict | None = None,
        priority: TaskPriority = TaskPriority.MEDIUM,
        timeout_seconds: float = 300.0,
        max_retries: int = 2,
        workflow_id: str | None = None,
    ) -> AgentTask:
        """Add a task to the queue. Returns the queued task."""
        task = AgentTask(
            id=str(uuid.uuid4()),
            agent_name=agent_name,
            action=action,
            args=args or {},
            priority=priority,
            timeout_seconds=timeout_seconds,
            max_retries=max_retries,
            workflow_id=workflow_id,
        )
        self._counter += 1
        heapq.heappush(
            self._heap, (-task.priority.value, self._counter, task)
        )
        self._tasks[task.id] = task
        if self._running:
            asyncio.create_task(self._notify())
        return task

    async def _notify(self) -> None:
        async with self._condition:
            self._condition.notify_all()

    def cancel(self, task_id: str) -> bool:
        """Cancel a pending task. Returns True if cancelled."""
        task = self._tasks.get(task_id)
        if task and task.status == TaskStatus.pending:
            task.status = TaskStatus.cancelled
            return True
        return False

    def get_task(self, task_id: str) -> AgentTask | None:
        return self._tasks.get(task_id)

    def list_tasks(self, status: TaskStatus | None = None, limit: int = 100) -> list[dict]:
        items = sorted(self._tasks.values(), key=lambda t: t.created_at, reverse=True)
        if status:
            items = [t for t in items if t.status == status]
        return [t.to_dict() for t in items[:limit]]

    def stats(self) -> dict:
        counts = {s.value: 0 for s in TaskStatus}
        for t in self._tasks.values():
            counts[t.status.value] += 1
        counts["queued"] = len(self._heap)
        return counts

    async def _worker_loop(self, worker_id: int) -> None:
        while self._running:
            task = await self._pop_next()
            if task is None:
                async with self._condition:
                    await self._condition.wait()
                continue
            await self._execute(task)

    async def _pop_next(self) -> AgentTask | None:
        """Pop the highest-priority pending task from the heap."""
        candidates = []
        while self._heap:
            _, _, task = heapq.heappop(self._heap)
            if task.status == TaskStatus.pending:
                return task
            # Skip cancelled tasks; keep them in _tasks for history
        return None

    async def _execute(self, task: AgentTask) -> None:
        handler = self._handlers.get(task.agent_name)
        task.status = TaskStatus.running
        task.started_at = datetime.now(UTC)

        if handler is None:
            task.status = TaskStatus.failed
            task.last_error = f"No handler registered for agent '{task.agent_name}'"
            task.completed_at = datetime.now(UTC)
            return

        try:
            result = await asyncio.wait_for(
                handler(**task.args), timeout=task.timeout_seconds
            )
            task.result = result
            task.status = TaskStatus.completed
            task.completed_at = datetime.now(UTC)
        except TimeoutError:
            task.status = TaskStatus.timed_out
            task.last_error = f"Task timed out after {task.timeout_seconds}s"
            task.completed_at = datetime.now(UTC)
        except Exception as exc:
            task.last_error = str(exc)
            if task.retry_count < task.max_retries:
                task.retry_count += 1
                task.status = TaskStatus.pending
                # Re-enqueue with backoff: 2^retry_count seconds
                backoff = 2 ** task.retry_count
                self._counter += 1
                heapq.heappush(
                    self._heap, (-task.priority.value, self._counter, task)
                )
                asyncio.create_task(self._sleep_and_notify(backoff))
            else:
                task.status = TaskStatus.failed
                task.completed_at = datetime.now(UTC)

    async def _sleep_and_notify(self, seconds: float) -> None:
        await asyncio.sleep(seconds)
        async with self._condition:
            self._condition.notify_all()


_task_queue: TaskQueue | None = None


def get_task_queue() -> TaskQueue:
    """Return the process-wide singleton task queue."""
    global _task_queue
    if _task_queue is None:
        _task_queue = TaskQueue()
    return _task_queue
