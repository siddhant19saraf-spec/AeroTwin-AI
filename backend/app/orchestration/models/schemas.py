from datetime import datetime
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

from app.orchestration.models.enums import (
    AgentRole,
    ExecutionMode,
    NotificationChannel,
    RetryStrategy,
    TaskPriority,
    TaskStatus,
    WorkflowStatus,
    WorkflowType,
)


class WorkflowConfig(BaseModel):
    workflow_type: WorkflowType
    execution_mode: ExecutionMode = ExecutionMode.SEQUENTIAL
    priority: TaskPriority = TaskPriority.MEDIUM
    timeout_seconds: int = 600
    max_retries: int = 3
    retry_strategy: RetryStrategy = RetryStrategy.EXPONENTIAL_BACKOFF
    parallel_agents: list[AgentRole] = []
    sequential_agents: list[AgentRole] = []
    notify_on_completion: bool = True
    notify_on_failure: bool = True
    channels: list[NotificationChannel] = [NotificationChannel.IN_APP]


class WorkflowInstance(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    workflow_type: WorkflowType
    status: WorkflowStatus = WorkflowStatus.PENDING
    config: WorkflowConfig
    created_at: datetime = Field(default_factory=datetime.utcnow)
    started_at: datetime | None = None
    completed_at: datetime | None = None
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    duration_ms: float | None = None
    error: str | None = None
    retry_count: int = 0
    current_step: str | None = None
    total_steps: int = 0
    completed_steps: int = 0
    context: dict[str, Any] = {}
    artifacts: dict[str, Any] = {}
    initiated_by: str | None = None
    tower_id: str | None = None
    mission_id: str | None = None
    inspection_id: str | None = None


class WorkflowStep(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    workflow_id: str
    step_number: int
    agent_role: AgentRole | str
    status: TaskStatus = TaskStatus.PENDING
    started_at: datetime | None = None
    completed_at: datetime | None = None
    duration_ms: float | None = None
    input_data: dict[str, Any] = {}
    output_data: dict[str, Any] = {}
    error: str | None = None
    retry_count: int = 0
    decision: str | None = None
    confidence: float | None = None


class WorkflowSummary(BaseModel):
    id: str
    workflow_type: WorkflowType
    status: WorkflowStatus
    priority: TaskPriority
    created_at: datetime
    completed_at: datetime | None
    duration_ms: float | None
    tower_id: str | None
    agent_count: int
    error: str | None


class WorkflowCreateRequest(BaseModel):
    workflow_type: WorkflowType
    tower_id: str | None = None
    mission_id: str | None = None
    inspection_id: str | None = None
    execution_mode: ExecutionMode = ExecutionMode.SEQUENTIAL
    priority: TaskPriority = TaskPriority.MEDIUM
    timeout_seconds: int = 600
    max_retries: int = 3
    context: dict[str, Any] = {}
    initiated_by: str | None = None


class WorkflowListResponse(BaseModel):
    workflows: list[WorkflowSummary]
    total: int
    page: int
    page_size: int
