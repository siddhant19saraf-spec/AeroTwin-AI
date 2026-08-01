"""
AeroTwin AI — Workflow Orchestrator

Top-level orchestration facade that coordinates the entire workflow
lifecycle. Integrates the state machine, scheduler, execution manager,
event bus, audit trail, metrics, and notification systems.

This is the central nervous system of AeroTwin AI.

Design:
- Facade pattern unifying all orchestration subsystems
- Complete workflow lifecycle management
- Event-driven architecture
- Comprehensive observability
- Horizontal scaling support
"""

from datetime import datetime
from typing import Any

import structlog

from app.audit.recorder import record_audit_entry
from app.config import get_settings
from app.notifications.manager import get_notification_manager
from app.orchestration.execution_manager import ExecutionManager, get_execution_manager
from app.orchestration.failure_recovery import FailureRecovery, get_failure_recovery
from app.orchestration.models.enums import (
    TaskPriority,
    WorkflowStatus,
    WorkflowType,
)
from app.orchestration.models.schemas import (
    WorkflowConfig,
    WorkflowCreateRequest,
    WorkflowInstance,
    WorkflowListResponse,
    WorkflowStep,
    WorkflowSummary,
)
from app.orchestration.retry_manager import RetryManager, get_retry_manager
from app.orchestration.scheduler import TaskScheduler, get_task_scheduler
from app.orchestration.state_machine import WorkflowStateMachine
from app.orchestration.timeout_manager import TimeoutManager, get_timeout_manager

logger = structlog.get_logger(__name__)


class WorkflowOrchestrator:
    """Top-level facade coordinating the entire workflow lifecycle."""

    def __init__(self) -> None:
        self._state_machine = WorkflowStateMachine()
        self._scheduler: TaskScheduler = get_task_scheduler()
        self._execution_manager: ExecutionManager = get_execution_manager()
        self._retry_manager: RetryManager = get_retry_manager()
        self._timeout_manager: TimeoutManager = get_timeout_manager()
        self._failure_recovery: FailureRecovery = get_failure_recovery()

        self._workflows: dict[str, WorkflowInstance] = {}
        self._steps: dict[str, list[WorkflowStep]] = {}

    async def create_workflow(self, request: WorkflowCreateRequest) -> WorkflowInstance:
        """Validate and create a new workflow instance from a request."""
        config = WorkflowConfig(
            workflow_type=request.workflow_type,
            execution_mode=request.execution_mode,
            priority=request.priority,
            timeout_seconds=request.timeout_seconds,
            max_retries=request.max_retries,
        )

        workflow = WorkflowInstance(
            workflow_type=request.workflow_type,
            config=config,
            context=request.context,
            initiated_by=request.initiated_by,
            tower_id=request.tower_id,
            mission_id=request.mission_id,
            inspection_id=request.inspection_id,
        )

        self._workflows[workflow.id] = workflow

        await record_audit_entry(
            action="workflow.created",
            resource_type="workflow",
            resource_id=workflow.id,
            details=f"Workflow of type {workflow.workflow_type.value} created",
            status="success",
            workflow_id=workflow.id,
            input_data=request.model_dump(),
        )

        from app.events.dispatcher import dispatch_event as _de
        from app.orchestration.models.enums import EventCategory as _ec
        await _de(
            event_type="workflow.created",
            category=_ec.WORKFLOW,
            source="orchestrator",
            data={"workflow_id": workflow.id, "workflow_type": workflow.workflow_type.value},
            workflow_id=workflow.id,
        )

        logger.info("Workflow created", workflow_id=workflow.id, type=workflow.workflow_type.value)
        return workflow

    async def start_workflow(self, workflow_id: str) -> WorkflowInstance:
        """Transition a workflow to QUEUED and schedule it for execution."""
        workflow = self._get_workflow_or_raise(workflow_id)

        workflow = await self._state_machine.transition(workflow, WorkflowStatus.QUEUED)

        settings = get_settings()
        timeout = workflow.config.timeout_seconds or settings.agent_workflow_timeout_seconds

        self._timeout_manager.start_tracking(workflow_id, timeout)

        await self._scheduler.schedule_workflow(workflow)

        return workflow

    async def cancel_workflow(self, workflow_id: str) -> WorkflowInstance:
        """Cancel a running or pending workflow."""
        workflow = self._get_workflow_or_raise(workflow_id)

        if workflow.status not in (
            WorkflowStatus.QUEUED,
            WorkflowStatus.RUNNING,
            WorkflowStatus.PAUSED,
        ):
            raise ValueError(f"Cannot cancel workflow in status: {workflow.status.value}")

        await self._scheduler.cancel_scheduled(workflow_id)
        self._timeout_manager.stop_tracking(workflow_id)
        workflow = await self._state_machine.transition(workflow, WorkflowStatus.CANCELLED)
        return workflow

    async def pause_workflow(self, workflow_id: str) -> WorkflowInstance:
        """Pause a running workflow."""
        workflow = self._get_workflow_or_raise(workflow_id)

        if workflow.status != WorkflowStatus.RUNNING:
            raise ValueError(f"Cannot pause workflow in status: {workflow.status.value}")

        workflow = await self._state_machine.transition(workflow, WorkflowStatus.PAUSED)
        return workflow

    async def resume_workflow(self, workflow_id: str) -> WorkflowInstance:
        """Resume a paused workflow."""
        workflow = self._get_workflow_or_raise(workflow_id)

        if workflow.status != WorkflowStatus.PAUSED:
            raise ValueError(f"Cannot resume workflow in status: {workflow.status.value}")

        workflow = await self._state_machine.transition(workflow, WorkflowStatus.RUNNING)
        return workflow

    def get_workflow(self, workflow_id: str) -> WorkflowInstance | None:
        """Retrieve a workflow by ID."""
        return self._workflows.get(workflow_id)

    async def list_workflows(
        self,
        page: int = 1,
        page_size: int = 20,
        status_filter: WorkflowStatus | None = None,
        type_filter: WorkflowType | None = None,
    ) -> WorkflowListResponse:
        """List workflows with pagination and optional filters."""
        all_workflows = list(self._workflows.values())

        if status_filter:
            all_workflows = [w for w in all_workflows if w.status == status_filter]
        if type_filter:
            all_workflows = [w for w in all_workflows if w.workflow_type == type_filter]

        all_workflows.sort(key=lambda w: w.created_at, reverse=True)

        total = len(all_workflows)
        start = (page - 1) * page_size
        end = start + page_size
        page_workflows = all_workflows[start:end]

        summaries = [
            WorkflowSummary(
                id=w.id,
                workflow_type=w.workflow_type,
                status=w.status,
                priority=w.config.priority,
                created_at=w.created_at,
                completed_at=w.completed_at,
                duration_ms=w.duration_ms,
                tower_id=w.tower_id,
                agent_count=len(w.config.sequential_agents) + len(w.config.parallel_agents),
                error=w.error,
            )
            for w in page_workflows
        ]

        return WorkflowListResponse(
            workflows=summaries,
            total=total,
            page=page,
            page_size=page_size,
        )

    async def get_workflow_steps(self, workflow_id: str) -> list[WorkflowStep]:
        """Return the steps associated with a workflow."""
        workflow = self._get_workflow_or_raise(workflow_id)
        steps = self._steps.get(workflow_id, [])
        if not steps:
            steps = self._execution_manager.build_steps(workflow)
            self._steps[workflow_id] = steps
        return steps

    async def get_workflow_summary(self) -> WorkflowSummary:
        """Return a summary across all workflows (uses first workflow as placeholder)."""
        workflows = list(self._workflows.values())
        if not workflows:
            return WorkflowSummary(
                id="",
                workflow_type=WorkflowType.INSPECTION_PIPELINE,
                status=WorkflowStatus.PENDING,
                priority=TaskPriority.MEDIUM,
                created_at=datetime.utcnow(),
                completed_at=None,
                duration_ms=None,
                tower_id=None,
                agent_count=0,
                error=None,
            )
        w = workflows[0]
        return WorkflowSummary(
            id=w.id,
            workflow_type=w.workflow_type,
            status=w.status,
            priority=w.config.priority,
            created_at=w.created_at,
            completed_at=w.completed_at,
            duration_ms=w.duration_ms,
            tower_id=w.tower_id,
            agent_count=len(w.config.sequential_agents) + len(w.config.parallel_agents),
            error=w.error,
        )

    async def get_stats(self) -> dict[str, Any]:
        """Return comprehensive orchestration statistics."""
        all_workflows = list(self._workflows.values())
        total = len(all_workflows)
        by_status: dict[str, int] = {}
        by_type: dict[str, int] = {}

        for w in all_workflows:
            by_status[w.status.value] = by_status.get(w.status.value, 0) + 1
            by_type[w.workflow_type.value] = by_type.get(w.workflow_type.value, 0) + 1

        scheduler_stats = await self._scheduler.get_stats()
        timeout_stats = {
            "tracked": len(self._timeout_manager._tracked),
        }

        return {
            "total_workflows": total,
            "by_status": by_status,
            "by_type": by_type,
            "scheduler": scheduler_stats,
            "timeout_manager": timeout_stats,
        }

    async def _on_step_completed(
        self, workflow_id: str, step: WorkflowStep
    ) -> None:
        """Internal handler called when a step completes successfully."""
        workflow = self._workflows.get(workflow_id)
        if workflow is None:
            return

        if step.status.value == "completed":
            workflow.completed_steps += 1

        workflow.updated_at = datetime.utcnow()

    async def _on_workflow_completed(self, workflow_id: str) -> None:
        """Internal handler called when a workflow completes."""
        self._timeout_manager.stop_tracking(workflow_id)

        from app.events.dispatcher import dispatch_event as _de
        from app.orchestration.models.enums import EventCategory as _ec
        await _de(
            event_type="workflow.completed",
            category=_ec.WORKFLOW,
            source="orchestrator",
            data={"workflow_id": workflow_id, "status": "completed"},
            workflow_id=workflow_id,
        )

        logger.info("Workflow completed", workflow_id=workflow_id)

    async def _on_workflow_failed(
        self, workflow_id: str, error: str
    ) -> None:
        """Internal handler called when a workflow fails."""
        self._timeout_manager.stop_tracking(workflow_id)

        from app.events.dispatcher import dispatch_event as _de
        from app.orchestration.models.enums import EventCategory as _ec
        await _de(
            event_type="workflow.failed",
            category=_ec.WORKFLOW,
            source="orchestrator",
            data={"workflow_id": workflow_id, "error": error},
            workflow_id=workflow_id,
        )

        try:
            manager = get_notification_manager()
            await manager.notify_workflow_failure(
                workflow_id=workflow_id,
                error=error,
            )
        except Exception:
            logger.exception("Failed to send failure notification", workflow_id=workflow_id)

        logger.error("Workflow failed", workflow_id=workflow_id, error=error)

    def _get_workflow_or_raise(self, workflow_id: str) -> WorkflowInstance:
        """Get a workflow by ID or raise ValueError."""
        workflow = self._workflows.get(workflow_id)
        if workflow is None:
            raise ValueError(f"Workflow not found: {workflow_id}")
        return workflow


_orchestrator_instance: WorkflowOrchestrator | None = None


def get_workflow_orchestrator() -> WorkflowOrchestrator:
    """Return the singleton WorkflowOrchestrator instance."""
    global _orchestrator_instance
    if _orchestrator_instance is None:
        _orchestrator_instance = WorkflowOrchestrator()
    return _orchestrator_instance
