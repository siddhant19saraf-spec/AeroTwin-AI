"""Workflow engine — lifecycle management for multi-agent workflows.

A workflow is a sequence of steps, each executed by an agent. The engine:
- Creates workflows with a defined step list
- Executes steps in order (or by priority)
- Tracks execution state, timing, and results per step
- Supports recovery: failed steps can be retried or skipped
- Persists execution history for the operations dashboard
"""

import uuid
from collections.abc import Callable, Coroutine
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any


class WorkflowStatus(str, Enum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"
    cancelled = "cancelled"
    awaiting_approval = "awaiting_approval"


@dataclass
class WorkflowStep:
    """A single step in a workflow, executed by one agent."""

    agent_name: str
    action: str = "process"
    args: dict = field(default_factory=dict)
    order: int = 0
    status: str = "pending"
    started_at: datetime | None = None
    completed_at: datetime | None = None
    result: Any = None
    error: str | None = None
    retry_count: int = 0

    def to_dict(self) -> dict:
        return {
            "agent_name": self.agent_name,
            "action": self.action,
            "order": self.order,
            "status": self.status,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "error": self.error,
            "retry_count": self.retry_count,
        }


@dataclass
class WorkflowExecution:
    """Full record of a workflow execution."""

    id: str
    name: str
    status: WorkflowStatus = WorkflowStatus.pending
    steps: list[WorkflowStep] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    started_at: datetime | None = None
    completed_at: datetime | None = None
    context_keys: list[str] = field(default_factory=list)
    error: str | None = None
    priority: int = 1

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "status": self.status.value,
            "steps": [s.to_dict() for s in self.steps],
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "context_keys": self.context_keys,
            "error": self.error,
            "priority": self.priority,
        }

    @property
    def progress(self) -> float:
        if not self.steps:
            return 0.0
        done = sum(1 for s in self.steps if s.status in ("completed", "failed", "skipped"))
        return round(done / len(self.steps) * 100, 1)


class WorkflowEngine:
    """Executes and tracks multi-agent workflows."""

    def __init__(self) -> None:
        self._workflows: dict[str, WorkflowExecution] = {}
        self._step_executors: dict[str, Callable[..., Coroutine]] = {}

    def register_step_executor(
        self, agent_name: str, executor: Callable[..., Coroutine]
    ) -> None:
        """Register an async executor for a given agent's steps."""
        self._step_executors[agent_name] = executor

    def create_workflow(
        self,
        name: str,
        agent_sequence: list[str],
        priority: int = 1,
    ) -> WorkflowExecution:
        """Create a workflow from an ordered list of agent names."""
        workflow = WorkflowExecution(
            id=str(uuid.uuid4()),
            name=name,
            priority=priority,
            steps=[
                WorkflowStep(agent_name=agent, action="process", order=i)
                for i, agent in enumerate(agent_sequence)
            ],
        )
        self._workflows[workflow.id] = workflow
        return workflow

    def get_workflow(self, workflow_id: str) -> WorkflowExecution | None:
        return self._workflows.get(workflow_id)

    def list_workflows(self, status: WorkflowStatus | None = None, limit: int = 50) -> list[dict]:
        items = sorted(
            self._workflows.values(),
            key=lambda w: (w.created_at, -w.priority),
            reverse=True,
        )
        if status:
            items = [w for w in items if w.status == status]
        return [w.to_dict() for w in items[:limit]]

    def list_history(self, limit: int = 50) -> list[dict]:
        """Return completed/failed workflows as execution history."""
        items = [
            w for w in self._workflows.values()
            if w.status in (WorkflowStatus.completed, WorkflowStatus.failed, WorkflowStatus.cancelled)
        ]
        items.sort(key=lambda w: w.created_at, reverse=True)
        return [w.to_dict() for w in items[:limit]]

    async def run_workflow(
        self,
        workflow_id: str,
        context_provider: Callable[[], dict] | None = None,
        context_updater: Callable[[str, Any], None] | None = None,
    ) -> WorkflowExecution:
        """Execute all steps of a workflow in order.

        Args:
            workflow_id: The workflow to execute.
            context_provider: Callable returning shared context dict (e.g. ContextStore snapshot).
            context_updater: Callable(key, value) to write shared context.
        """
        workflow = self._workflows.get(workflow_id)
        if workflow is None:
            raise KeyError(f"Workflow '{workflow_id}' not found")

        workflow.status = WorkflowStatus.running
        workflow.started_at = datetime.now(UTC)

        for step in workflow.steps:
            if workflow.status == WorkflowStatus.cancelled:
                break
            executor = self._step_executors.get(step.agent_name)
            if executor is None:
                step.status = "failed"
                step.error = f"No executor registered for '{step.agent_name}'"
                workflow.error = step.error
                workflow.status = WorkflowStatus.failed
                workflow.completed_at = datetime.now(UTC)
                return workflow

            step.status = "running"
            step.started_at = datetime.now(UTC)
            try:
                result = await executor(
                    context=context_provider() if context_provider else {},
                    **step.args,
                )
                step.result = result
                step.status = "completed"
                step.completed_at = datetime.now(UTC)
                if context_updater is not None and isinstance(result, dict):
                    for key, value in result.items():
                        context_updater(f"{step.agent_name}_{key}", value)
                    workflow.context_keys = list(
                        workflow.context_keys or []
                    )
            except Exception as exc:
                step.error = str(exc)
                step.status = "failed"
                workflow.error = str(exc)
                workflow.status = WorkflowStatus.failed
                workflow.completed_at = datetime.now(UTC)
                return workflow

        workflow.status = WorkflowStatus.completed
        workflow.completed_at = datetime.now(UTC)
        return workflow

    async def run_workflow_with_context(
        self,
        workflow_id: str,
        context_store: Any,
    ) -> WorkflowExecution:
        """Execute a workflow with ContextStore-backed shared memory."""
        async def provider() -> dict:
            return context_store.workflow_snapshot(workflow_id)

        def updater(key: str, value: Any) -> None:
            context_store.set(key, value, workflow_id=workflow_id)

        return await self.run_workflow(
            workflow_id, context_provider=provider, context_updater=updater
        )

    def cancel_workflow(self, workflow_id: str) -> bool:
        """Cancel a pending or running workflow."""
        workflow = self._workflows.get(workflow_id)
        if workflow and workflow.status in (
            WorkflowStatus.pending, WorkflowStatus.running,
        ):
            workflow.status = WorkflowStatus.cancelled
            workflow.completed_at = datetime.now(UTC)
            return True
        return False

    def recover_failed_workflow(
        self,
        workflow_id: str,
        retry_failed_steps: bool = True,
        skip_failed_steps: bool = False,
    ) -> WorkflowExecution | None:
        """Recover a failed workflow by retrying or skipping failed steps.

        Args:
            workflow_id: The workflow to recover.
            retry_failed_steps: If True, reset failed steps to pending.
            skip_failed_steps: If True, mark failed steps as skipped.
        """
        workflow = self._workflows.get(workflow_id)
        if workflow is None or workflow.status != WorkflowStatus.failed:
            return None

        for step in workflow.steps:
            if step.status == "failed":
                if skip_failed_steps:
                    step.status = "skipped"
                elif retry_failed_steps:
                    step.status = "pending"
                    step.error = None
                    step.retry_count += 1

        workflow.status = WorkflowStatus.pending
        workflow.error = None
        return workflow


_workflow_engine: WorkflowEngine | None = None


def get_workflow_engine() -> WorkflowEngine:
    """Return the process-wide singleton workflow engine."""
    global _workflow_engine
    if _workflow_engine is None:
        _workflow_engine = WorkflowEngine()
    return _workflow_engine
