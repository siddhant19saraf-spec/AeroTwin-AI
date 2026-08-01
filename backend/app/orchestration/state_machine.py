"""
AeroTwin AI — Workflow State Machine

Manages state transitions for workflow instances with validation,
callbacks, and event emission. Enforces valid state transitions
according to the workflow lifecycle.

State Diagram:
    PENDING ──→ QUEUED ──→ RUNNING ──→ COMPLETED
                              │  │
                              │  ├──→ FAILED ──→ RETRYING ──→ RUNNING
                              │  │
                              │  └──→ TIMEOUT ──→ RETRYING ──→ RUNNING
                              │
                              ├──→ CANCELLED
                              │
                              └──→ PAUSED ──→ RUNNING

    ROLLING_BACK ──→ FAILED
"""

import logging
from datetime import datetime

from app.audit.recorder import record_audit_entry
from app.orchestration.models.enums import WorkflowStatus
from app.orchestration.models.schemas import WorkflowInstance

logger = logging.getLogger(__name__)


VALID_TRANSITIONS: dict[WorkflowStatus, set[WorkflowStatus]] = {
    WorkflowStatus.PENDING: {WorkflowStatus.QUEUED},
    WorkflowStatus.QUEUED: {WorkflowStatus.RUNNING, WorkflowStatus.CANCELLED},
    WorkflowStatus.RUNNING: {
        WorkflowStatus.COMPLETED,
        WorkflowStatus.FAILED,
        WorkflowStatus.CANCELLED,
        WorkflowStatus.PAUSED,
        WorkflowStatus.TIMEOUT,
    },
    WorkflowStatus.PAUSED: {WorkflowStatus.RUNNING, WorkflowStatus.CANCELLED},
    WorkflowStatus.FAILED: {WorkflowStatus.RETRYING, WorkflowStatus.ROLLING_BACK},
    WorkflowStatus.RETRYING: {WorkflowStatus.RUNNING, WorkflowStatus.FAILED},
    WorkflowStatus.TIMEOUT: {WorkflowStatus.RETRYING, WorkflowStatus.FAILED},
    WorkflowStatus.ROLLING_BACK: {WorkflowStatus.FAILED},
    WorkflowStatus.COMPLETED: set(),
    WorkflowStatus.CANCELLED: set(),
}


class WorkflowStateMachine:
    """Enforces valid workflow state transitions and emits events."""

    async def transition(
        self, workflow: WorkflowInstance, new_status: WorkflowStatus
    ) -> WorkflowInstance:
        """Validate and apply a state transition, emitting events and audit entries."""
        if not self.can_transition(workflow.status, new_status):
            raise ValueError(
                f"Invalid state transition: {workflow.status.value} -> {new_status.value} "
                f"for workflow {workflow.id}"
            )

        previous_status = workflow.status
        workflow.status = new_status
        workflow.updated_at = datetime.utcnow()

        if new_status == WorkflowStatus.RUNNING and previous_status != WorkflowStatus.RETRYING:
            workflow.started_at = workflow.started_at or datetime.utcnow()
        if new_status in (WorkflowStatus.COMPLETED, WorkflowStatus.FAILED, WorkflowStatus.CANCELLED):
            workflow.completed_at = datetime.utcnow()

        progress = self._compute_progress(workflow)
        current_step = workflow.current_step

        from app.events.dispatcher import dispatch_workflow_state_changed as _dsc
        await _dsc(
            workflow_id=workflow.id,
            previous_status=previous_status.value,
            new_status=new_status.value,
            current_step=current_step,
            progress=progress,
        )

        await record_audit_entry(
            action="workflow.state_changed",
            resource_type="workflow",
            resource_id=workflow.id,
            details=f"Workflow {workflow.id} transitioned from {previous_status.value} to {new_status.value}",
            status="success",
            workflow_id=workflow.id,
            input_data={"previous_status": previous_status.value, "new_status": new_status.value},
        )

        logger.info(
            "Workflow state transition",
            workflow_id=workflow.id,
            from_status=previous_status.value,
            to_status=new_status.value,
        )

        return workflow

    @staticmethod
    def can_transition(current: WorkflowStatus, target: WorkflowStatus) -> bool:
        """Check whether moving from current to target status is valid."""
        allowed = VALID_TRANSITIONS.get(current, set())
        return target in allowed

    @staticmethod
    def get_valid_transitions(status: WorkflowStatus) -> list[WorkflowStatus]:
        """Return all valid next states from the given status."""
        return sorted(VALID_TRANSITIONS.get(status, set()), key=lambda s: s.value)

    @staticmethod
    def _compute_progress(workflow: WorkflowInstance) -> float:
        if workflow.total_steps == 0:
            return 0.0
        return round(workflow.completed_steps / workflow.total_steps, 4)
