"""FastAPI integration routes for the ADK multi-agent system.

Mounts agent execution endpoints under /api/v1/agent/ to trigger
inspection workflows, plus AI Operations Center endpoints for the
agent registry, workflow engine, task queue, and event bus.
"""

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.agents.infra import (
    AgentEventType,
    WorkflowStatus,
    get_agent_event_bus,
    get_agent_registry,
    get_task_queue,
    get_workflow_engine,
)
from app.agents.orchestrator.master import (
    AGENT_CHAIN,
    run_supervised_pipeline,
    start_workflow,
)

router = APIRouter()


class AgentRunRequest(BaseModel):
    """Request body to trigger the multi-agent inspection pipeline."""
    message: str = Field(..., description="Natural language inspection request")
    user_id: str | None = None


class AgentEventResponse(BaseModel):
    """A single event produced during agent execution."""
    author: str | None = None
    is_final: bool = False
    content: str | None = None
    actions: str | None = None


class AgentRunResponse(BaseModel):
    """Final response from the agent pipeline run."""
    workflow_id: str
    status: str
    events: list[AgentEventResponse] = Field(default_factory=list)
    final_output: str | None = None
    workflow_summary: dict | None = None
    generated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


@router.post("/inspect", response_model=AgentRunResponse)
async def run_inspection(request: AgentRunRequest) -> AgentRunResponse:
    """Execute the full multi-agent inspection pipeline.

    Accepts a natural language inspection request and runs all agents
    (weather, mission planner, drone operations, vision inspection,
    digital twin, predictive maintenance, safety, executive reporting,
    notification) in sequence under orchestration supervision.
    """
    events: list[AgentEventResponse] = []
    final_output: str | None = None
    workflow_summary: dict | None = None
    workflow_id = str(uuid.uuid4())

    async for event in run_supervised_pipeline(
        user_message=request.message,
        user_id=request.user_id,
        workflow=start_workflow(),
    ):
        if "workflow" in event:
            workflow_summary = event["workflow"]
            workflow_id = workflow_summary["id"]
            continue
        event_resp = AgentEventResponse(
            author=event["author"],
            is_final=event["is_final"],
            content=event["content"],
            actions=event["actions"],
        )
        events.append(event_resp)
        if event["is_final"] and event["content"]:
            final_output = event["content"]

    return AgentRunResponse(
        workflow_id=workflow_id,
        status=(
            workflow_summary.get("status", "failed")
            if workflow_summary else ("completed" if final_output else "failed")
        ),
        events=events,
        final_output=final_output,
        workflow_summary=workflow_summary,
    )


@router.get("/health")
async def agent_health() -> dict:
    """Health check for the agent subsystem."""
    registry = get_agent_registry()
    return {
        "status": "ok",
        "agents": AGENT_CHAIN,
        "total_agents": len(AGENT_CHAIN),
        "registry_summary": registry.health_summary(),
    }


@router.get("/registry")
async def agent_registry_endpoint() -> dict:
    """List all registered agents with capabilities and health."""
    registry = get_agent_registry()
    return {
        "status": "ok",
        "agents": registry.list_agents(),
        "summary": registry.health_summary(),
    }


@router.get("/workflows")
async def list_workflows(
    status: WorkflowStatus | None = None,
    limit: int = 50,
    history: bool = False,
) -> dict:
    """List workflow executions, optionally filtered by status."""
    engine = get_workflow_engine()
    items = engine.list_history(limit) if history else engine.list_workflows(status, limit)
    return {"status": "ok", "workflows": items}


@router.get("/workflows/{workflow_id}")
async def get_workflow(workflow_id: str) -> dict:
    """Retrieve a single workflow execution with its steps."""
    engine = get_workflow_engine()
    workflow = engine.get_workflow(workflow_id)
    if workflow is None:
        return {"status": "not_found", "workflow_id": workflow_id}
    return {"status": "ok", "workflow": workflow.to_dict()}


@router.post("/workflows/{workflow_id}/recover")
async def recover_workflow(workflow_id: str) -> dict:
    """Recover a failed workflow by resetting failed steps for retry."""
    engine = get_workflow_engine()
    workflow = engine.recover_failed_workflow(workflow_id)
    if workflow is None:
        return {"status": "not_found", "workflow_id": workflow_id}
    return {
        "status": "ok",
        "workflow_id": workflow_id,
        "message": "Workflow reset for retry.",
        "workflow": workflow.to_dict(),
    }


@router.post("/workflows/{workflow_id}/cancel")
async def cancel_workflow(workflow_id: str) -> dict:
    """Cancel a pending or running workflow."""
    engine = get_workflow_engine()
    cancelled = engine.cancel_workflow(workflow_id)
    return {
        "status": "ok" if cancelled else "not_found",
        "workflow_id": workflow_id,
        "cancelled": cancelled,
    }


@router.get("/task-queue")
async def task_queue_stats() -> dict:
    """Queue statistics for the agent task queue."""
    queue = get_task_queue()
    return {"status": "ok", "queue": queue.stats()}


@router.get("/events")
async def event_bus_history(
    event_type: AgentEventType | None = None,
    source: str | None = None,
    limit: int = 50,
) -> dict:
    """Recent events published on the agent event bus."""
    bus = get_agent_event_bus()
    return {
        "status": "ok",
        "events": bus.history(event_type=event_type, source=source, limit=limit),
        "stats": bus.stats(),
    }
