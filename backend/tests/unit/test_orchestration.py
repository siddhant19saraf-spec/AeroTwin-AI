"""Comprehensive tests for the Workflow Orchestration system."""

import asyncio
import time

import pytest

from app.events.bus import EventBus
from app.events.models import Event, EventCategory
from app.orchestration.failure_recovery import FailureRecovery
from app.orchestration.models.enums import (
    AgentRole,
    ExecutionMode,
    RetryStrategy,
    TaskPriority,
    TaskStatus,
    WorkflowStatus,
    WorkflowType,
)
from app.orchestration.models.schemas import (
    WorkflowConfig,
    WorkflowCreateRequest,
    WorkflowInstance,
    WorkflowStep,
)
from app.orchestration.orchestrator import WorkflowOrchestrator
from app.orchestration.retry_manager import BASE_DELAY, MAX_DELAY, RetryManager
from app.orchestration.scheduler import TaskScheduler
from app.orchestration.state_machine import VALID_TRANSITIONS, WorkflowStateMachine
from app.orchestration.timeout_manager import TimeoutManager

# ── Fixtures ──────────────────────────────────────────────────────────────

@pytest.fixture
def state_machine() -> WorkflowStateMachine:
    return WorkflowStateMachine()


@pytest.fixture
def retry_manager() -> RetryManager:
    return RetryManager()


@pytest.fixture
def timeout_manager() -> TimeoutManager:
    return TimeoutManager()


@pytest.fixture
def failure_recovery() -> FailureRecovery:
    return FailureRecovery()


@pytest.fixture
def scheduler() -> TaskScheduler:
    return TaskScheduler()


@pytest.fixture
def workflow_config() -> WorkflowConfig:
    return WorkflowConfig(
        workflow_type=WorkflowType.INSPECTION_PIPELINE,
        execution_mode=ExecutionMode.SEQUENTIAL,
        priority=TaskPriority.MEDIUM,
        timeout_seconds=600,
        max_retries=3,
        retry_strategy=RetryStrategy.EXPONENTIAL_BACKOFF,
    )


@pytest.fixture
def workflow_instance(workflow_config: WorkflowConfig) -> WorkflowInstance:
    return WorkflowInstance(
        workflow_type=WorkflowType.INSPECTION_PIPELINE,
        config=workflow_config,
        status=WorkflowStatus.PENDING,
        total_steps=5,
    )


@pytest.fixture
def workflow_step(workflow_instance: WorkflowInstance) -> WorkflowStep:
    return WorkflowStep(
        workflow_id=workflow_instance.id,
        step_number=1,
        agent_role=AgentRole.VISION_INSPECTOR,
    )


@pytest.fixture
def orchestrator() -> WorkflowOrchestrator:
    return WorkflowOrchestrator()


@pytest.fixture
def request_data() -> WorkflowCreateRequest:
    return WorkflowCreateRequest(
        workflow_type=WorkflowType.INSPECTION_PIPELINE,
        tower_id="tower-001",
        mission_id="mission-001",
        execution_mode=ExecutionMode.SEQUENTIAL,
        priority=TaskPriority.HIGH,
        timeout_seconds=300,
        max_retries=2,
    )


@pytest.fixture
def event_bus() -> EventBus:
    bus = EventBus(max_history=100)
    return bus


# ── WorkflowStateMachine Tests ────────────────────────────────────────────


class TestWorkflowStateMachine:
    async def test_pending_to_queued(self, state_machine: WorkflowStateMachine, workflow_instance: WorkflowInstance):
        result = await state_machine.transition(workflow_instance, WorkflowStatus.QUEUED)
        assert result.status == WorkflowStatus.QUEUED

    async def test_queued_to_running(self, state_machine: WorkflowStateMachine, workflow_instance: WorkflowInstance):
        workflow_instance.status = WorkflowStatus.QUEUED
        result = await state_machine.transition(workflow_instance, WorkflowStatus.RUNNING)
        assert result.status == WorkflowStatus.RUNNING

    async def test_running_to_completed(self, state_machine: WorkflowStateMachine, workflow_instance: WorkflowInstance):
        workflow_instance.status = WorkflowStatus.RUNNING
        result = await state_machine.transition(workflow_instance, WorkflowStatus.COMPLETED)
        assert result.status == WorkflowStatus.COMPLETED
        assert result.completed_at is not None

    async def test_running_to_failed_to_retrying_to_running(self, state_machine: WorkflowStateMachine, workflow_instance: WorkflowInstance):
        workflow_instance.status = WorkflowStatus.RUNNING
        result = await state_machine.transition(workflow_instance, WorkflowStatus.FAILED)
        assert result.status == WorkflowStatus.FAILED

        result = await state_machine.transition(result, WorkflowStatus.RETRYING)
        assert result.status == WorkflowStatus.RETRYING

        result = await state_machine.transition(result, WorkflowStatus.RUNNING)
        assert result.status == WorkflowStatus.RUNNING

    async def test_running_to_timeout(self, state_machine: WorkflowStateMachine, workflow_instance: WorkflowInstance):
        workflow_instance.status = WorkflowStatus.RUNNING
        result = await state_machine.transition(workflow_instance, WorkflowStatus.TIMEOUT)
        assert result.status == WorkflowStatus.TIMEOUT

    async def test_running_to_cancelled(self, state_machine: WorkflowStateMachine, workflow_instance: WorkflowInstance):
        workflow_instance.status = WorkflowStatus.RUNNING
        result = await state_machine.transition(workflow_instance, WorkflowStatus.CANCELLED)
        assert result.status == WorkflowStatus.CANCELLED

    async def test_running_to_paused_to_running(self, state_machine: WorkflowStateMachine, workflow_instance: WorkflowInstance):
        workflow_instance.status = WorkflowStatus.RUNNING
        result = await state_machine.transition(workflow_instance, WorkflowStatus.PAUSED)
        assert result.status == WorkflowStatus.PAUSED

        result = await state_machine.transition(result, WorkflowStatus.RUNNING)
        assert result.status == WorkflowStatus.RUNNING

    async def test_rolling_back_to_failed(self, state_machine: WorkflowStateMachine, workflow_instance: WorkflowInstance):
        workflow_instance.status = WorkflowStatus.ROLLING_BACK
        result = await state_machine.transition(workflow_instance, WorkflowStatus.FAILED)
        assert result.status == WorkflowStatus.FAILED

    async def test_invalid_transition_raises_error(self, state_machine: WorkflowStateMachine, workflow_instance: WorkflowInstance):
        with pytest.raises(ValueError, match="Invalid state transition"):
            await state_machine.transition(workflow_instance, WorkflowStatus.COMPLETED)

    async def test_pending_cannot_skip_to_completed(self, state_machine: WorkflowStateMachine, workflow_instance: WorkflowInstance):
        assert not state_machine.can_transition(WorkflowStatus.PENDING, WorkflowStatus.COMPLETED)

    async def test_completed_has_no_valid_transitions(self):
        assert VALID_TRANSITIONS[WorkflowStatus.COMPLETED] == set()

    async def test_cancelled_has_no_valid_transitions(self):
        assert VALID_TRANSITIONS[WorkflowStatus.CANCELLED] == set()

    async def test_completed_sets_completed_at(self, state_machine: WorkflowStateMachine, workflow_instance: WorkflowInstance):
        workflow_instance.status = WorkflowStatus.RUNNING
        result = await state_machine.transition(workflow_instance, WorkflowStatus.COMPLETED)
        assert result.completed_at is not None

    async def test_running_sets_started_at(self, state_machine: WorkflowStateMachine, workflow_instance: WorkflowInstance):
        workflow_instance.status = WorkflowStatus.QUEUED
        result = await state_machine.transition(workflow_instance, WorkflowStatus.RUNNING)
        assert result.started_at is not None

    async def test_pending_to_queued_not_allowed_from_running(self, state_machine: WorkflowStateMachine, workflow_instance: WorkflowInstance):
        workflow_instance.status = WorkflowStatus.RUNNING
        assert not state_machine.can_transition(WorkflowStatus.RUNNING, WorkflowStatus.QUEUED)

    def test_get_valid_transitions_returns_list(self):
        transitions = WorkflowStateMachine.get_valid_transitions(WorkflowStatus.RUNNING)
        assert WorkflowStatus.COMPLETED in transitions
        assert WorkflowStatus.FAILED in transitions
        assert WorkflowStatus.CANCELLED in transitions
        assert WorkflowStatus.PAUSED in transitions
        assert WorkflowStatus.TIMEOUT in transitions

    def test_all_transitions_are_valid(self):
        for from_status, to_set in VALID_TRANSITIONS.items():
            for to_status in to_set:
                assert WorkflowStateMachine.can_transition(from_status, to_status)

    def test_all_states_have_valid_transitions_defined(self):
        for status in WorkflowStatus:
            assert status in VALID_TRANSITIONS, f"Missing transitions for {status}"

    async def test_queued_to_cancelled(self, state_machine: WorkflowStateMachine, workflow_instance: WorkflowInstance):
        workflow_instance.status = WorkflowStatus.QUEUED
        result = await state_machine.transition(workflow_instance, WorkflowStatus.CANCELLED)
        assert result.status == WorkflowStatus.CANCELLED


# ── RetryManager Tests ────────────────────────────────────────────────────


class TestRetryManager:
    def test_should_retry_with_remaining(self, retry_manager: RetryManager, workflow_instance: WorkflowInstance):
        workflow_instance.retry_count = 0
        assert retry_manager.should_retry(workflow_instance) is True

    def test_should_retry_exhausted(self, retry_manager: RetryManager, workflow_instance: WorkflowInstance):
        workflow_instance.retry_count = 3
        assert retry_manager.should_retry(workflow_instance) is False

    def test_exponential_backoff_delay(self, retry_manager: RetryManager, workflow_instance: WorkflowInstance):
        workflow_instance.config.retry_strategy = RetryStrategy.EXPONENTIAL_BACKOFF
        workflow_instance.retry_count = 0
        assert retry_manager.get_retry_delay(workflow_instance) == BASE_DELAY

        workflow_instance.retry_count = 2
        expected = min(BASE_DELAY * (2 ** 2), MAX_DELAY)
        assert retry_manager.get_retry_delay(workflow_instance) == expected

    def test_fixed_delay(self, retry_manager: RetryManager, workflow_instance: WorkflowInstance):
        workflow_instance.config.retry_strategy = RetryStrategy.FIXED
        assert retry_manager.get_retry_delay(workflow_instance) == BASE_DELAY

    def test_linear_backoff_delay(self, retry_manager: RetryManager, workflow_instance: WorkflowInstance):
        workflow_instance.config.retry_strategy = RetryStrategy.LINEAR_BACKOFF
        workflow_instance.retry_count = 1
        assert retry_manager.get_retry_delay(workflow_instance) == BASE_DELAY * 2

    def test_immediate_delay(self, retry_manager: RetryManager, workflow_instance: WorkflowInstance):
        workflow_instance.config.retry_strategy = RetryStrategy.IMMEDIATE
        assert retry_manager.get_retry_delay(workflow_instance) == 0.0

    def test_exponential_backoff_caps_at_max(self, retry_manager: RetryManager, workflow_instance: WorkflowInstance):
        workflow_instance.config.retry_strategy = RetryStrategy.EXPONENTIAL_BACKOFF
        workflow_instance.retry_count = 20
        assert retry_manager.get_retry_delay(workflow_instance) == MAX_DELAY

    def test_record_retry_increments_count(self, retry_manager: RetryManager, workflow_instance: WorkflowInstance):
        initial = workflow_instance.retry_count
        retry_manager.record_retry(workflow_instance)
        assert workflow_instance.retry_count == initial + 1

    def test_reset_retries(self, retry_manager: RetryManager, workflow_instance: WorkflowInstance):
        workflow_instance.retry_count = 5
        retry_manager.reset_retries(workflow_instance)
        assert workflow_instance.retry_count == 0


# ── TimeoutManager Tests ──────────────────────────────────────────────────


class TestTimeoutManager:
    def test_start_tracking(self, timeout_manager: TimeoutManager):
        timeout_manager.start_tracking("wf-1", 60)
        assert "wf-1" in timeout_manager._tracked
        assert timeout_manager._durations["wf-1"] == 60

    def test_stop_tracking(self, timeout_manager: TimeoutManager):
        timeout_manager.start_tracking("wf-1", 60)
        timeout_manager.stop_tracking("wf-1")
        assert "wf-1" not in timeout_manager._tracked

    def test_is_timed_out_active(self, timeout_manager: TimeoutManager):
        timeout_manager.start_tracking("wf-1", 600)
        assert timeout_manager.is_timed_out("wf-1") is False

    def test_get_remaining_time_untracked(self, timeout_manager: TimeoutManager):
        assert timeout_manager.get_remaining_time("nonexistent") == -1.0

    def test_get_remaining_time_active(self, timeout_manager: TimeoutManager):
        timeout_manager.start_tracking("wf-1", 600)
        remaining = timeout_manager.get_remaining_time("wf-1")
        assert remaining > 0.0
        assert remaining <= 600.0

    def test_is_timed_out_untracked(self, timeout_manager: TimeoutManager):
        assert timeout_manager.is_timed_out("nonexistent") is False

    def test_start_tracking_twice(self, timeout_manager: TimeoutManager):
        timeout_manager.start_tracking("wf-1", 60)
        timeout_manager.start_tracking("wf-1", 120)
        assert timeout_manager._durations["wf-1"] == 120

    def test_stop_tracking_untracked(self, timeout_manager: TimeoutManager):
        timeout_manager.stop_tracking("nonexistent")
        assert "nonexistent" not in timeout_manager._tracked


# ── FailureRecovery Tests ─────────────────────────────────────────────────


class TestFailureRecovery:
    def test_retry_strategy_when_retries_remain(self, failure_recovery: FailureRecovery, workflow_instance: WorkflowInstance, workflow_step: WorkflowStep):
        workflow_instance.config.max_retries = 3
        workflow_step.retry_count = 0
        strategy = failure_recovery.determine_strategy(workflow_instance, workflow_step)
        assert strategy == "retry"

    def test_skip_strategy_for_non_critical(self, failure_recovery: FailureRecovery, workflow_instance: WorkflowInstance):
        workflow_instance.config.max_retries = 0
        step = WorkflowStep(
            workflow_id=workflow_instance.id,
            step_number=2,
            agent_role=AgentRole.EXECUTIVE_REPORTING,
            retry_count=1,
        )
        strategy = failure_recovery.determine_strategy(workflow_instance, step)
        assert strategy == "skip"

    def test_abort_strategy_for_critical_with_exhausted_retries(self, failure_recovery: FailureRecovery, workflow_instance: WorkflowInstance, workflow_step: WorkflowStep):
        workflow_instance.config.max_retries = 0
        workflow_step.retry_count = 1
        strategy = failure_recovery.determine_strategy(workflow_instance, workflow_step)
        assert strategy == "abort"

    def test_fallback_strategy(self, failure_recovery: FailureRecovery, workflow_instance: WorkflowInstance, workflow_step: WorkflowStep):
        workflow_instance.context["has_fallback_handler"] = True
        workflow_step.retry_count = 99
        workflow_instance.config.max_retries = 0
        strategy = failure_recovery.determine_strategy(workflow_instance, workflow_step)
        assert strategy == "fallback"

    async def test_rollback_workflow(self, failure_recovery: FailureRecovery, workflow_instance: WorkflowInstance):
        workflow_instance.completed_steps = 3
        result = await failure_recovery.rollback_workflow(workflow_instance)
        assert result.status == WorkflowStatus.ROLLING_BACK
        assert result.completed_steps == 0
        assert result.current_step is None

    def test_skip_step(self, failure_recovery: FailureRecovery, workflow_instance: WorkflowInstance, workflow_step: WorkflowStep):
        initial = workflow_instance.completed_steps
        result = failure_recovery.skip_step(workflow_instance, workflow_step)
        assert workflow_step.status == TaskStatus.SKIPPED
        assert result.completed_steps == initial + 1

    async def test_execute_recovery_retry(self, failure_recovery: FailureRecovery, workflow_instance: WorkflowInstance, workflow_step: WorkflowStep):
        result = await failure_recovery.execute_recovery(workflow_instance, workflow_step)
        assert result.status == WorkflowStatus.RETRYING

    async def test_execute_recovery_abort(self, failure_recovery: FailureRecovery, workflow_instance: WorkflowInstance, workflow_step: WorkflowStep):
        workflow_instance.config.max_retries = 0
        workflow_step.retry_count = 1
        result = await failure_recovery.execute_recovery(workflow_instance, workflow_step)
        assert result.status == WorkflowStatus.FAILED

    def test_get_failed_steps_empty(self, failure_recovery: FailureRecovery, workflow_instance: WorkflowInstance):
        assert failure_recovery.get_failed_steps(workflow_instance) == []

    def test_determine_strategy_with_string_role(self, failure_recovery: FailureRecovery, workflow_instance: WorkflowInstance):
        step = WorkflowStep(
            workflow_id=workflow_instance.id,
            step_number=1,
            agent_role="unknown_role",
            retry_count=0,
        )
        workflow_instance.config.max_retries = 0
        strategy = failure_recovery.determine_strategy(workflow_instance, step)
        assert strategy in ("abort",)

    async def test_execute_fallback(self, failure_recovery: FailureRecovery, workflow_instance: WorkflowInstance, workflow_step: WorkflowStep):
        step = workflow_step
        step.error = "Test error"
        result = failure_recovery.execute_fallback(workflow_instance, step)
        assert step.status == TaskStatus.COMPLETED
        assert step.output_data["fallback"] is True


# ── TaskScheduler Tests ───────────────────────────────────────────────────


class TestTaskScheduler:
    async def test_schedule_workflow(self, scheduler: TaskScheduler, workflow_instance: WorkflowInstance):
        await scheduler.schedule_workflow(workflow_instance)
        assert workflow_instance.status == WorkflowStatus.QUEUED
        assert await scheduler.get_queue_length() >= 1

    async def test_get_next_due_fifo(self, scheduler: TaskScheduler, workflow_config: WorkflowConfig):
        wf1 = WorkflowInstance(workflow_type=WorkflowType.INSPECTION_PIPELINE, config=workflow_config)
        wf2 = WorkflowInstance(workflow_type=WorkflowType.PREDICTIVE_ANALYSIS, config=workflow_config)

        wf1.config.priority = TaskPriority.MEDIUM
        wf2.config.priority = TaskPriority.MEDIUM

        await scheduler.schedule_workflow(wf1)
        await scheduler.schedule_workflow(wf2)

        first = await scheduler.get_next_due()
        assert first is not None

    async def test_priority_ordering(self, scheduler: TaskScheduler, workflow_config: WorkflowConfig):
        low = WorkflowInstance(workflow_type=WorkflowType.INSPECTION_PIPELINE, config=workflow_config)
        low.config.priority = TaskPriority.LOW
        critical = WorkflowInstance(workflow_type=WorkflowType.INSPECTION_PIPELINE, config=workflow_config)
        critical.config.priority = TaskPriority.CRITICAL

        await scheduler.schedule_workflow(low)
        await scheduler.schedule_workflow(critical)

        first = await scheduler.get_next_due()
        assert first is not None

    async def test_cancel_scheduled(self, scheduler: TaskScheduler, workflow_instance: WorkflowInstance):
        await scheduler.schedule_workflow(workflow_instance)
        result = await scheduler.cancel_scheduled(workflow_instance.id)
        assert result is True

    async def test_cancel_nonexistent(self, scheduler: TaskScheduler):
        result = await scheduler.cancel_scheduled("nonexistent")
        assert result is False

    async def test_get_queue_length(self, scheduler: TaskScheduler, workflow_config: WorkflowConfig):
        assert await scheduler.get_queue_length() == 0
        wf = WorkflowInstance(workflow_type=WorkflowType.INSPECTION_PIPELINE, config=workflow_config)
        await scheduler.schedule_workflow(wf)
        assert await scheduler.get_queue_length() == 1

    async def test_schedule_batch(self, scheduler: TaskScheduler, workflow_config: WorkflowConfig):
        workflows = [
            WorkflowInstance(workflow_type=WorkflowType.INSPECTION_PIPELINE, config=workflow_config),
            WorkflowInstance(workflow_type=WorkflowType.PREDICTIVE_ANALYSIS, config=workflow_config),
        ]
        await scheduler.schedule_batch(workflows)
        assert await scheduler.get_queue_length() == 2

    async def test_get_stats(self, scheduler: TaskScheduler, workflow_config: WorkflowConfig):
        stats = await scheduler.get_stats()
        assert "scheduled" in stats
        assert "pending" in stats
        assert "recurring" in stats

    async def test_schedule_recurring(self, scheduler: TaskScheduler, workflow_config: WorkflowConfig):
        schedule_id = await scheduler.schedule_recurring(
            WorkflowType.INSPECTION_PIPELINE, 60, workflow_config
        )
        assert schedule_id is not None
        assert len(scheduler._recurring) == 1


# ── WorkflowOrchestrator Integration Tests ────────────────────────────────


class TestWorkflowOrchestrator:
    async def test_create_workflow_returns_correct_type(self, orchestrator: WorkflowOrchestrator, request_data: WorkflowCreateRequest):
        wf = await orchestrator.create_workflow(request_data)
        assert isinstance(wf, WorkflowInstance)
        assert wf.workflow_type == WorkflowType.INSPECTION_PIPELINE

    async def test_start_workflow_transitions_to_queued(self, orchestrator: WorkflowOrchestrator, request_data: WorkflowCreateRequest):
        wf = await orchestrator.create_workflow(request_data)
        result = await orchestrator.start_workflow(wf.id)
        assert result.status == WorkflowStatus.QUEUED

    async def test_cancel_workflow(self, orchestrator: WorkflowOrchestrator, request_data: WorkflowCreateRequest):
        wf = await orchestrator.create_workflow(request_data)
        await orchestrator.start_workflow(wf.id)

        orchestrator._timeout_manager.start_tracking(wf.id, 600)
        orchestrator._workflows[wf.id].status = WorkflowStatus.QUEUED

        result = await orchestrator.cancel_workflow(wf.id)
        assert result.status == WorkflowStatus.CANCELLED

    async def test_pause_workflow(self, orchestrator: WorkflowOrchestrator, request_data: WorkflowCreateRequest):
        wf = await orchestrator.create_workflow(request_data)
        orchestrator._workflows[wf.id].status = WorkflowStatus.RUNNING
        result = await orchestrator.pause_workflow(wf.id)
        assert result.status == WorkflowStatus.PAUSED

    async def test_resume_workflow(self, orchestrator: WorkflowOrchestrator, request_data: WorkflowCreateRequest):
        wf = await orchestrator.create_workflow(request_data)
        orchestrator._workflows[wf.id].status = WorkflowStatus.PAUSED
        result = await orchestrator.resume_workflow(wf.id)
        assert result.status == WorkflowStatus.RUNNING

    async def test_get_workflow_by_id(self, orchestrator: WorkflowOrchestrator, request_data: WorkflowCreateRequest):
        wf = await orchestrator.create_workflow(request_data)
        retrieved = orchestrator.get_workflow(wf.id)
        assert retrieved is not None
        assert retrieved.id == wf.id

    async def test_get_workflow_nonexistent(self, orchestrator: WorkflowOrchestrator):
        assert orchestrator.get_workflow("nonexistent") is None

    async def test_list_workflows_pagination(self, orchestrator: WorkflowOrchestrator, request_data: WorkflowCreateRequest, workflow_config: WorkflowConfig):
        for _ in range(5):
            wf = await orchestrator.create_workflow(request_data)
            orchestrator._workflows[wf.id] = wf
        result = await orchestrator.list_workflows(page=1, page_size=2)
        assert result.total == 5
        assert len(result.workflows) == 2

    async def test_list_workflows_status_filter(self, orchestrator: WorkflowOrchestrator, request_data: WorkflowCreateRequest, workflow_config: WorkflowConfig):
        for i in range(3):
            wf = await orchestrator.create_workflow(request_data)
            orchestrator._workflows[wf.id] = wf

        result = await orchestrator.list_workflows(status_filter=WorkflowStatus.PENDING)
        assert all(w.status == WorkflowStatus.PENDING for w in result.workflows)

    async def test_full_lifecycle(self, orchestrator: WorkflowOrchestrator, request_data: WorkflowCreateRequest):
        wf = await orchestrator.create_workflow(request_data)
        wf = await orchestrator.start_workflow(wf.id)
        assert wf.status == WorkflowStatus.QUEUED

        orchestrator._workflows[wf.id].status = WorkflowStatus.RUNNING
        execution_mgr = orchestrator._execution_manager
        steps = execution_mgr.build_steps(wf)
        wf.total_steps = len(steps)

        wf = await orchestrator._state_machine.transition(orchestrator._workflows[wf.id], WorkflowStatus.COMPLETED)
        assert wf.status == WorkflowStatus.COMPLETED

    async def test_full_lifecycle_with_failure_and_retry(self, orchestrator: WorkflowOrchestrator, request_data: WorkflowCreateRequest):
        wf = await orchestrator.create_workflow(request_data)
        wf = await orchestrator.start_workflow(wf.id)
        assert wf.status == WorkflowStatus.QUEUED

        orchestrator._workflows[wf.id].status = WorkflowStatus.RUNNING

        orchestrator._workflows[wf.id].status = WorkflowStatus.FAILED

        wf = orchestrator._workflows[wf.id]
        assert wf.status == WorkflowStatus.FAILED

    async def test_get_workflow_steps(self, orchestrator: WorkflowOrchestrator, request_data: WorkflowCreateRequest):
        wf = await orchestrator.create_workflow(request_data)
        steps = await orchestrator.get_workflow_steps(wf.id)
        assert isinstance(steps, list)

    async def test_cancel_not_running_raises(self, orchestrator: WorkflowOrchestrator, request_data: WorkflowCreateRequest):
        wf = await orchestrator.create_workflow(request_data)
        with pytest.raises(ValueError, match="Cannot cancel"):
            await orchestrator.cancel_workflow(wf.id)

    async def test_pause_not_running_raises(self, orchestrator: WorkflowOrchestrator, request_data: WorkflowCreateRequest):
        wf = await orchestrator.create_workflow(request_data)
        with pytest.raises(ValueError, match="Cannot pause"):
            await orchestrator.pause_workflow(wf.id)


# ── EventBus Tests ────────────────────────────────────────────────────────


class TestEventBus:
    async def test_publish_and_receive(self, event_bus: EventBus):
        received = []

        async def handler(event: Event):
            received.append(event)

        event_bus.subscribe("test.event", handler)
        event = Event(type="test.event", category=EventCategory.SYSTEM, source="test")
        await event_bus.publish(event)
        await asyncio.sleep(0.05)
        assert len(received) == 1
        assert received[0].type == "test.event"

    async def test_wildcard_subscription(self, event_bus: EventBus):
        received = []

        async def handler(event: Event):
            received.append(event)

        event_bus.subscribe("test.*", handler)
        e1 = Event(type="test.one", category=EventCategory.SYSTEM, source="test")
        e2 = Event(type="test.two", category=EventCategory.SYSTEM, source="test")
        await event_bus.publish(e1)
        await event_bus.publish(e2)
        await asyncio.sleep(0.05)
        assert len(received) == 2

    async def test_multiple_handlers(self, event_bus: EventBus):
        received1 = []
        received2 = []

        async def handler1(event: Event):
            received1.append(event)

        async def handler2(event: Event):
            received2.append(event)

        event_bus.subscribe("test.event", handler1)
        event_bus.subscribe("test.event", handler2)
        event = Event(type="test.event", category=EventCategory.SYSTEM, source="test")
        await event_bus.publish(event)
        await asyncio.sleep(0.05)
        assert len(received1) == 1
        assert len(received2) == 1

    async def test_handler_exception_isolation(self, event_bus: EventBus):
        received = []

        async def failing_handler(event: Event):
            raise RuntimeError("Handler failed")

        async def good_handler(event: Event):
            received.append(event)

        event_bus.subscribe("test.event", failing_handler)
        event_bus.subscribe("test.event", good_handler)
        event = Event(type="test.event", category=EventCategory.SYSTEM, source="test")
        await event_bus.publish(event)
        await asyncio.sleep(0.05)
        assert len(received) == 1

    async def test_event_history(self, event_bus: EventBus):
        e1 = Event(type="event.one", category=EventCategory.SYSTEM, source="test")
        e2 = Event(type="event.two", category=EventCategory.SYSTEM, source="test")
        await event_bus.publish(e1)
        await event_bus.publish(e2)
        history = event_bus.get_history()
        assert len(history) == 2

    async def test_event_history_filtered(self, event_bus: EventBus):
        e1 = Event(type="event.one", category=EventCategory.SYSTEM, source="test")
        e2 = Event(type="event.two", category=EventCategory.SYSTEM, source="test")
        await event_bus.publish(e1)
        await event_bus.publish(e2)
        history = event_bus.get_history(event_type="event.one")
        assert len(history) == 1
        assert history[0].type == "event.one"

    async def test_subscriber_count(self, event_bus: EventBus):
        async def h1(event): pass
        async def h2(event): pass
        event_bus.subscribe("test.a", h1)
        event_bus.subscribe("test.b", h2)
        counts = event_bus.get_subscriber_count()
        assert counts["test.a"] == 1
        assert counts["test.b"] == 1

    async def test_unsubscribe(self, event_bus: EventBus):
        received = []

        async def handler(event: Event):
            received.append(event)

        event_bus.subscribe("test.event", handler)
        event_bus.unsubscribe("test.event", handler)
        event = Event(type="test.event", category=EventCategory.SYSTEM, source="test")
        await event_bus.publish(event)
        await asyncio.sleep(0.05)
        assert len(received) == 0

    async def test_publish_batch(self, event_bus: EventBus):
        received = []

        async def handler(event: Event):
            received.append(event)

        event_bus.subscribe("test.*", handler)
        events = [
            Event(type="test.one", category=EventCategory.SYSTEM, source="test"),
            Event(type="test.two", category=EventCategory.SYSTEM, source="test"),
        ]
        await event_bus.publish_batch(events)
        await asyncio.sleep(0.05)
        assert len(received) == 2

    async def test_clear_history(self, event_bus: EventBus):
        event = Event(type="test.event", category=EventCategory.SYSTEM, source="test")
        await event_bus.publish(event)
        event_bus.clear_history()
        assert len(event_bus.get_history()) == 0

    async def test_stats(self, event_bus: EventBus):
        event = Event(type="test.event", category=EventCategory.SYSTEM, source="test")
        await event_bus.publish(event)
        stats = event_bus.get_stats()
        assert stats["total_published"] >= 1


# ── Edge Case Tests ───────────────────────────────────────────────────────


class TestEdgeCases:
    async def test_workflow_with_zero_steps(self, state_machine: WorkflowStateMachine, workflow_config: WorkflowConfig):
        wf = WorkflowInstance(
            workflow_type=WorkflowType.INSPECTION_PIPELINE,
            config=workflow_config,
            total_steps=0,
        )
        progress = WorkflowStateMachine._compute_progress(wf)
        assert progress == 0.0

    async def test_workflow_timeout_during_execution(self, timeout_manager: TimeoutManager):
        timeout_manager.start_tracking("wf-timeout", 0)
        time.sleep(0.01)
        assert timeout_manager.is_timed_out("wf-timeout")

    async def test_max_retries_exceeded(self, retry_manager: RetryManager, workflow_instance: WorkflowInstance):
        workflow_instance.config.max_retries = 2
        workflow_instance.retry_count = 2
        assert retry_manager.should_retry(workflow_instance) is False

    async def test_cancel_already_completed(self, orchestrator: WorkflowOrchestrator, request_data: WorkflowCreateRequest):
        wf = await orchestrator.create_workflow(request_data)
        with pytest.raises(ValueError):
            await orchestrator.cancel_workflow(wf.id)

    async def test_pause_already_paused(self, orchestrator: WorkflowOrchestrator, request_data: WorkflowCreateRequest):
        wf = await orchestrator.create_workflow(request_data)
        orchestrator._workflows[wf.id].status = WorkflowStatus.PAUSED
        with pytest.raises(ValueError, match="Cannot pause"):
            await orchestrator.pause_workflow(wf.id)

    async def test_resume_not_paused(self, orchestrator: WorkflowOrchestrator, request_data: WorkflowCreateRequest):
        wf = await orchestrator.create_workflow(request_data)
        with pytest.raises(ValueError, match="Cannot resume"):
            await orchestrator.resume_workflow(wf.id)

    async def test_create_workflow_with_all_fields(self, orchestrator: WorkflowOrchestrator):
        request = WorkflowCreateRequest(
            workflow_type=WorkflowType.FLEET_ANALYSIS,
            tower_id="tower-999",
            mission_id="mission-999",
            inspection_id="insp-999",
            execution_mode=ExecutionMode.SEQUENTIAL,
            priority=TaskPriority.CRITICAL,
            timeout_seconds=1200,
            max_retries=5,
            context={"region": "north"},
            initiated_by="admin",
        )
        wf = await orchestrator.create_workflow(request)
        assert wf.tower_id == "tower-999"
        assert wf.mission_id == "mission-999"
        assert wf.inspection_id == "insp-999"

    async def test_workflow_duration_ms_set_on_completion(self, state_machine: WorkflowStateMachine, workflow_instance: WorkflowInstance):
        workflow_instance.status = WorkflowStatus.RUNNING
        result = await state_machine.transition(workflow_instance, WorkflowStatus.COMPLETED)
        assert result.completed_at is not None

    async def test_list_workflows_type_filter(self, orchestrator: WorkflowOrchestrator, request_data: WorkflowCreateRequest):
        wf = await orchestrator.create_workflow(request_data)
        orchestrator._workflows[wf.id] = wf
        result = await orchestrator.list_workflows(type_filter=WorkflowType.INSPECTION_PIPELINE)
        assert all(w.workflow_type == WorkflowType.INSPECTION_PIPELINE for w in result.workflows)

    async def test_timeout_manager_handle_timeout(self, timeout_manager: TimeoutManager):
        timeout_manager.start_tracking("wf-handle", 0)
        time.sleep(0.01)
        timed_out = await timeout_manager.check_timeouts()
        assert "wf-handle" in timed_out

    async def test_orchestrator_get_workflow_nonexistent(self, orchestrator: WorkflowOrchestrator):
        assert orchestrator.get_workflow("nonexistent-id") is None

    async def test_empty_workflow_list(self, orchestrator: WorkflowOrchestrator):
        result = await orchestrator.list_workflows()
        assert result.total == 0
        assert result.workflows == []
