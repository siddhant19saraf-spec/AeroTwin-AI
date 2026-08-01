from datetime import datetime
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class AuditEntry(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    actor: str = "system"
    actor_type: str = "system"  # user, agent, system
    agent: str | None = None
    action: str  # e.g., "workflow.started", "prediction.completed"
    resource_type: str  # e.g., "inspection", "tower", "workflow"
    resource_id: str | None = None
    details: str | None = None
    input_data: dict[str, Any] = {}
    output_data: dict[str, Any] = {}
    decision: str | None = None
    duration_ms: float | None = None
    confidence: float | None = None
    status: str = "success"
    workflow_id: str | None = None
    correlation_id: str | None = None
    ip_address: str | None = None
    user_agent: str | None = None


class AuditQuery(BaseModel):
    actor: str | None = None
    action: str | None = None
    resource_type: str | None = None
    resource_id: str | None = None
    status: str | None = None
    start_time: datetime | None = None
    end_time: datetime | None = None
    workflow_id: str | None = None
    page: int = 1
    page_size: int = 50
