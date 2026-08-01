"""FastAPI router for orchestration endpoints."""

import logging

from fastapi import APIRouter, HTTPException, Query

from app.orchestration.models.enums import WorkflowStatus, WorkflowType
from app.orchestration.models.schemas import (
    WorkflowCreateRequest,
    WorkflowInstance,
    WorkflowListResponse,
    WorkflowStep,
)
from app.orchestration.orchestrator import get_workflow_orchestrator

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/workflows", response_model=WorkflowInstance, status_code=201)
async def create_workflow(request: WorkflowCreateRequest) -> WorkflowInstance:
    """Create and start a new workflow."""
    orchestrator = get_workflow_orchestrator()
    try:
        workflow = await orchestrator.create_workflow(request)
        workflow = await orchestrator.start_workflow(workflow.id)
        return workflow
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


class TriggerInspectionRequest(WorkflowCreateRequest):
    workflow_type: WorkflowType = WorkflowType.INSPECTION_PIPELINE
    execution_mode: str = "sequential"


class TriggerPredictionRequest(WorkflowCreateRequest):
    workflow_type: WorkflowType = WorkflowType.PREDICTIVE_ANALYSIS
    execution_mode: str = "sequential"


@router.get("/workflows", response_model=WorkflowListResponse)
async def list_workflows(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status: WorkflowStatus | None = Query(default=None),
    workflow_type: WorkflowType | None = Query(default=None),
) -> WorkflowListResponse:
    """List workflows with pagination and optional filters."""
    orchestrator = get_workflow_orchestrator()
    return await orchestrator.list_workflows(
        page=page,
        page_size=page_size,
        status_filter=status,
        type_filter=workflow_type,
    )


@router.get("/workflows/{workflow_id}", response_model=WorkflowInstance)
async def get_workflow(workflow_id: str) -> WorkflowInstance:
    """Get workflow details by ID."""
    orchestrator = get_workflow_orchestrator()
    workflow = orchestrator.get_workflow(workflow_id)
    if workflow is None:
        raise HTTPException(status_code=404, detail=f"Workflow {workflow_id} not found")
    return workflow


@router.post("/workflows/{workflow_id}/cancel", response_model=WorkflowInstance)
async def cancel_workflow(workflow_id: str) -> WorkflowInstance:
    """Cancel a running or pending workflow."""
    orchestrator = get_workflow_orchestrator()
    try:
        return await orchestrator.cancel_workflow(workflow_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/workflows/{workflow_id}/pause", response_model=WorkflowInstance)
async def pause_workflow(workflow_id: str) -> WorkflowInstance:
    """Pause a running workflow."""
    orchestrator = get_workflow_orchestrator()
    try:
        return await orchestrator.pause_workflow(workflow_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/workflows/{workflow_id}/resume", response_model=WorkflowInstance)
async def resume_workflow(workflow_id: str) -> WorkflowInstance:
    """Resume a paused workflow."""
    orchestrator = get_workflow_orchestrator()
    try:
        return await orchestrator.resume_workflow(workflow_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/workflows/{workflow_id}/steps", response_model=list[WorkflowStep])
async def get_workflow_steps(workflow_id: str) -> list[WorkflowStep]:
    """Get steps for a specific workflow."""
    orchestrator = get_workflow_orchestrator()
    try:
        return await orchestrator.get_workflow_steps(workflow_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/stats")
async def get_stats() -> dict:
    """Get orchestration statistics."""
    orchestrator = get_workflow_orchestrator()
    return await orchestrator.get_stats()


@router.post("/trigger/inspection", response_model=WorkflowInstance, status_code=201)
async def trigger_inspection_pipeline(request: TriggerInspectionRequest) -> WorkflowInstance:
    """Trigger an inspection pipeline workflow."""
    orchestrator = get_workflow_orchestrator()
    try:
        workflow = await orchestrator.create_workflow(request)
        workflow = await orchestrator.start_workflow(workflow.id)
        return workflow
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/trigger/prediction", response_model=WorkflowInstance, status_code=201)
async def trigger_prediction_workflow(request: TriggerPredictionRequest) -> WorkflowInstance:
    """Trigger a predictive analysis workflow."""
    orchestrator = get_workflow_orchestrator()
    try:
        workflow = await orchestrator.create_workflow(request)
        workflow = await orchestrator.start_workflow(workflow.id)
        return workflow
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
