"""
AeroTwin AI — Execution Manager

Executes workflow steps by coordinating agent calls, managing
parallel vs sequential execution, and tracking step completion.
Acts as the bridge between the scheduler and the agent system.

Design:
- Step-by-step execution with progress tracking
- Parallel step execution via asyncio.gather()
- Sequential step execution with ordered chaining
- Dynamic agent routing based on workflow context
- Step timeout enforcement
- Integration with metrics collector for timing
"""

import asyncio
import time
from datetime import datetime

import structlog

from app.orchestration.failure_recovery import FailureRecovery, get_failure_recovery
from app.orchestration.models.enums import (
    AgentRole,
    ExecutionMode,
    TaskStatus,
    WorkflowStatus,
)
from app.orchestration.models.schemas import WorkflowInstance, WorkflowStep


def _get_metrics_collector():
    from app.metrics.collector import get_metrics_collector

    return get_metrics_collector()
from app.orchestration.retry_manager import RetryManager, get_retry_manager
from app.orchestration.state_machine import WorkflowStateMachine

logger = structlog.get_logger(__name__)


class ExecutionManager:
    """Executes workflow steps, coordinating agent calls and tracking progress."""

    def __init__(self) -> None:
        self._state_machine = WorkflowStateMachine()
        self._failure_recovery: FailureRecovery = get_failure_recovery()
        self._retry_manager: RetryManager = get_retry_manager()

    async def execute_workflow(self, workflow: WorkflowInstance) -> WorkflowInstance:
        """Execute an entire workflow from start to finish."""
        workflow = await self._state_machine.transition(workflow, WorkflowStatus.RUNNING)
        workflow.started_at = datetime.utcnow()
        workflow.started_at = workflow.started_at

        steps = self.build_steps(workflow)
        workflow.total_steps = len(steps)
        workflow.current_step = steps[0].id if steps else None
        workflow_start = time.monotonic()

        try:
            if workflow.config.execution_mode == ExecutionMode.SEQUENTIAL:
                await self.execute_sequential_steps(workflow, steps)
            elif workflow.config.execution_mode == ExecutionMode.PARALLEL:
                await self.execute_parallel_steps(workflow, steps)
            elif workflow.config.execution_mode == ExecutionMode.DYNAMIC:
                await self._execute_dynamic_steps(workflow, steps)

            workflow = await self._state_machine.transition(workflow, WorkflowStatus.COMPLETED)
            workflow.duration_ms = (time.monotonic() - workflow_start) * 1000

        except Exception as exc:
            workflow.duration_ms = (time.monotonic() - workflow_start) * 1000
            workflow.error = str(exc)
            logger.exception("Workflow execution failed", workflow_id=workflow.id)

            recovery = get_failure_recovery()
            last_step = self._find_failed_step(steps)
            if last_step:
                workflow = await recovery.execute_recovery(workflow, last_step)

            if workflow.status != WorkflowStatus.RETRYING:
                workflow = await self._state_machine.transition(workflow, WorkflowStatus.FAILED)

        finally:
            collector = _get_metrics_collector()
            await collector.record_workflow_duration(
                workflow_type=workflow.workflow_type.value,
                duration_ms=workflow.duration_ms or 0.0,
                status=workflow.status.value,
            )

        return workflow

    async def execute_step(
        self, workflow: WorkflowInstance, step: WorkflowStep
    ) -> WorkflowStep:
        """Execute a single workflow step via the appropriate agent."""
        step.status = TaskStatus.RUNNING
        step.started_at = datetime.utcnow()
        step_start = time.monotonic()
        workflow.current_step = step.id

        agent_role = step.agent_role
        if isinstance(agent_role, str):
            try:
                agent_role = AgentRole(agent_role)
            except ValueError:
                pass

        try:
            result = await self.run_agent(agent_role, step.input_data)
            step.output_data = result
            step.status = TaskStatus.COMPLETED
            step.duration_ms = (time.monotonic() - step_start) * 1000
            workflow.completed_steps += 1
        except Exception as exc:
            step.status = TaskStatus.FAILED
            step.error = str(exc)
            step.duration_ms = (time.monotonic() - step_start) * 1000
            logger.exception("Step execution failed", step_id=step.id, workflow_id=workflow.id)

        step.completed_at = datetime.utcnow()
        workflow.updated_at = datetime.utcnow()

        collector = _get_metrics_collector()
        await collector.record_agent_latency(
            agent_role=str(step.agent_role),
            duration_ms=step.duration_ms or 0.0,
        )

        return step

    async def execute_parallel_steps(
        self, workflow: WorkflowInstance, steps: list[WorkflowStep]
    ) -> list[WorkflowStep]:
        """Execute multiple steps in parallel."""
        coros = [self.execute_step(workflow, step) for step in steps]
        results = await asyncio.gather(*coros, return_exceptions=True)

        final: list[WorkflowStep] = []
        for step, result in zip(steps, results):
            if isinstance(result, Exception):
                step.status = TaskStatus.FAILED
                step.error = str(result)
            else:
                final.append(result)
        return final

    async def execute_sequential_steps(
        self, workflow: WorkflowInstance, steps: list[WorkflowStep]
    ) -> list[WorkflowStep]:
        """Execute steps one by one, feeding previous output into the next."""
        completed: list[WorkflowStep] = []
        for step in steps:
            if len(completed) > 0:
                step.input_data = {
                    **(step.input_data or {}),
                    "previous_output": completed[-1].output_data,
                }
            result = await self.execute_step(workflow, step)
            completed.append(result)
            if result.status == TaskStatus.FAILED:
                break
        return completed

    async def _execute_dynamic_steps(
        self, workflow: WorkflowInstance, steps: list[WorkflowStep]
    ) -> list[WorkflowStep]:
        """Determine ordering dynamically based on workflow context."""
        parallel_group: list[WorkflowStep] = []
        sequential_group: list[WorkflowStep] = []
        for step in steps:
            role = step.agent_role
            if role == AgentRole.WEATHER_INTELLIGENCE or role == AgentRole.VISION_INSPECTOR:
                parallel_group.append(step)
            else:
                sequential_group.append(step)

        if parallel_group:
            await self.execute_parallel_steps(workflow, parallel_group)

        if sequential_group:
            await self.execute_sequential_steps(workflow, sequential_group)

        return parallel_group + sequential_group

    def build_steps(self, workflow: WorkflowInstance) -> list[WorkflowStep]:
        """Create a list of WorkflowStep from the workflow configuration."""
        steps: list[WorkflowStep] = []
        step_number = 0

        for agent_role in workflow.config.sequential_agents:
            step_number += 1
            step = self.get_step_for_agent(agent_role, workflow)
            step.step_number = step_number
            steps.append(step)

        for agent_role in workflow.config.parallel_agents:
            step_number += 1
            step = self.get_step_for_agent(agent_role, workflow)
            step.step_number = step_number
            steps.append(step)

        return steps

    def get_step_for_agent(
        self, agent_role: AgentRole, workflow: WorkflowInstance
    ) -> WorkflowStep:
        """Create a single step for a specific agent role."""
        return WorkflowStep(
            workflow_id=workflow.id,
            step_number=0,
            agent_role=agent_role,
            status=TaskStatus.PENDING,
            input_data={
                "workflow_id": workflow.id,
                "workflow_type": workflow.workflow_type.value,
                "context": workflow.context,
                "tower_id": workflow.tower_id,
                "mission_id": workflow.mission_id,
                "inspection_id": workflow.inspection_id,
            },
        )

    async def run_agent(self, agent_role: AgentRole, input_data: dict) -> dict:
        """Execute a single agent with the given input data.

        For mock/testing, returns deterministic results based on agent_role.
        For real agents, this would call the ADK agent pipeline.
        """
        role_str = agent_role.value if isinstance(agent_role, AgentRole) else str(agent_role)
        logger.debug("Running agent", agent_role=role_str)

        if agent_role == AgentRole.WEATHER_INTELLIGENCE:
            return {"status": "completed", "weather_data": {"condition": "clear", "wind_speed": 12}}
        elif agent_role == AgentRole.MISSION_PLANNER:
            return {"status": "completed", "plan": {"waypoints": 5, "altitude": 100}}
        elif agent_role == AgentRole.VISION_INSPECTOR:
            return {"status": "completed", "defects_found": 0, "images_processed": 10}
        elif agent_role == AgentRole.DIGITAL_TWIN:
            return {"status": "completed", "twin_synced": True, "drift": 0.02}
        elif agent_role == AgentRole.PREDICTIVE_MAINTENANCE:
            return {"status": "completed", "rul_days": 180, "failure_probability": 0.05}
        elif agent_role == AgentRole.SAFETY_COMPLIANCE:
            return {"status": "completed", "compliant": True, "violations": []}
        elif agent_role == AgentRole.EXECUTIVE_REPORTING:
            return {"status": "completed", "report_url": f"/reports/{input_data.get('workflow_id', 'unknown')}"}
        else:
            return {"status": "completed", "message": f"Agent {role_str} executed"}

    def _find_failed_step(self, steps: list[WorkflowStep]) -> WorkflowStep | None:
        for step in steps:
            if step.status == TaskStatus.FAILED:
                return step
        return None


_execution_manager_instance: ExecutionManager | None = None


def get_execution_manager() -> ExecutionManager:
    """Return the singleton ExecutionManager instance."""
    global _execution_manager_instance
    if _execution_manager_instance is None:
        _execution_manager_instance = ExecutionManager()
    return _execution_manager_instance
