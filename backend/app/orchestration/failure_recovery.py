"""
AeroTwin AI — Failure Recovery

Handles workflow and step failures by determining the appropriate
recovery strategy. Supports retry, rollback, skip, and abort
recovery modes.

Recovery Strategies:
1. RETRY: Attempt the failed step again (with backoff)
2. ROLLBACK: Undo completed steps, then fail
3. SKIP: Skip the failed step and continue (for non-critical steps)
4. ABORT: Immediately fail the entire workflow
5. FALLBACK: Execute a fallback step instead
"""

from datetime import datetime

import structlog

from app.orchestration.models.enums import AgentRole, TaskStatus, WorkflowStatus
from app.orchestration.models.schemas import WorkflowInstance, WorkflowStep

logger = structlog.get_logger(__name__)

NON_CRITICAL_ROLES = {AgentRole.EXECUTIVE_REPORTING}


class FailureRecovery:
    """Determines and executes recovery strategies for failed workflow steps."""

    def determine_strategy(self, workflow: WorkflowInstance, failed_step: WorkflowStep) -> str:
        """Determine the appropriate recovery strategy for a failed step.

        Returns one of: "retry", "rollback", "skip", "abort", "fallback".
        """
        step_role = failed_step.agent_role
        if isinstance(step_role, str):
            try:
                step_role = AgentRole(step_role)
            except ValueError:
                pass

        has_retries = failed_step.retry_count < workflow.config.max_retries
        is_non_critical = isinstance(step_role, AgentRole) and step_role in NON_CRITICAL_ROLES

        if has_retries:
            return "retry"
        if workflow.context.get("has_fallback_handler"):
            return "fallback"
        if is_non_critical:
            return "skip"
        return "abort"

    async def execute_recovery(
        self, workflow: WorkflowInstance, failed_step: WorkflowStep
    ) -> WorkflowInstance:
        """Execute the determined recovery strategy for a failed step."""
        strategy = self.determine_strategy(workflow, failed_step)
        logger.info(
            "Executing recovery strategy",
            workflow_id=workflow.id,
            step_id=failed_step.id,
            strategy=strategy,
        )

        if strategy == "retry":
            workflow.status = WorkflowStatus.RETRYING
        elif strategy == "rollback":
            workflow = await self.rollback_workflow(workflow)
        elif strategy == "skip":
            workflow = self.skip_step(workflow, failed_step)
        elif strategy == "fallback":
            workflow = self.execute_fallback(workflow, failed_step)
        elif strategy == "abort":
            workflow.status = WorkflowStatus.FAILED
            workflow.error = f"Step {failed_step.step_number} failed: {failed_step.error}"

        workflow.updated_at = datetime.utcnow()
        return workflow

    async def rollback_workflow(self, workflow: WorkflowInstance) -> WorkflowInstance:
        """Mark the workflow as rolling back and reset completed steps."""
        workflow.status = WorkflowStatus.ROLLING_BACK
        workflow.completed_steps = 0
        workflow.current_step = None
        workflow.updated_at = datetime.utcnow()
        logger.info("Workflow rollback initiated", workflow_id=workflow.id)
        return workflow

    def skip_step(self, workflow: WorkflowInstance, step: WorkflowStep) -> WorkflowInstance:
        """Mark a step as skipped and continue."""
        step.status = TaskStatus.SKIPPED
        workflow.completed_steps += 1
        workflow.updated_at = datetime.utcnow()
        logger.info("Step skipped", workflow_id=workflow.id, step_id=step.id)
        return workflow

    def execute_fallback(self, workflow: WorkflowInstance, step: WorkflowStep) -> WorkflowInstance:
        """Execute fallback logic for a failed step.

        Creates a synthetic fallback step result to allow the workflow to continue.
        """
        fallback_output = {
            "fallback": True,
            "original_error": step.error,
            "message": f"Fallback executed for step {step.step_number}",
        }
        step.output_data = fallback_output
        step.status = TaskStatus.COMPLETED
        workflow.completed_steps += 1
        workflow.updated_at = datetime.utcnow()
        logger.info("Fallback executed for step", workflow_id=workflow.id, step_id=step.id)
        return workflow

    def get_failed_steps(self, workflow: WorkflowInstance) -> list[WorkflowStep]:
        """Return list of steps with failed status (currently none stored — returns empty)."""
        return []


_failure_recovery_instance: FailureRecovery | None = None


def get_failure_recovery() -> FailureRecovery:
    """Return the singleton FailureRecovery instance."""
    global _failure_recovery_instance
    if _failure_recovery_instance is None:
        _failure_recovery_instance = FailureRecovery()
    return _failure_recovery_instance
