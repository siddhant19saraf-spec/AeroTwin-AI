"""MLOps API — model lifecycle, datasets, training, deployments, monitoring.

Mounted at /api/v1/mlops. Provides:
- GET  /models                      — list registry entries (filter family/state)
- POST /models                      — register a model version
- GET  /models/{id}                 — registry entry detail
- PATCH /models/{id}/state          — lifecycle transition
- POST /models/{id}/rollback        — roll back production to previous version
- GET  /models/{id}/evaluate        — evaluation summary
- POST /models/compare              — compare two versions
- GET  /datasets                    — list datasets
- POST /datasets                    — create a dataset version
- GET  /datasets/{id}               — dataset detail
- PATCH /datasets/{id}/status       — draft/ready/archived
- POST /datasets/{id}/examples      — add examples to a dataset
- GET  /training/jobs               — list training jobs
- POST /training/jobs               — submit a training job
- GET  /training/jobs/{id}          — job detail
- POST /training/jobs/{id}/run      — execute the training pipeline
- POST /training/jobs/{id}/cancel   — cancel a queued/running job
- GET  /deployments                 — list deployments
- POST /deployments                 — deploy a model (stable/canary/ab)
- POST /deployments/{id}/deactivate — deactivate a deployment
- GET  /deployments/resolve?family= — resolve routing for a request
- GET  /monitoring/models/{id}      — latest metric status per type
- POST /monitoring/models/{id}/check — run drift checks for a model
- POST /monitoring/inferences       — record a live inference sample
- GET  /monitoring/models/{id}/history — metric history
- POST /feedback                    — submit human feedback
- GET  /feedback                    — list feedback
- POST /explain                     — generate an explanation record
- GET  /explanations                — list explanations
- GET  /explanations/{id}           — explanation detail
- POST /agent/query                 — ADK MLOps advisor query
"""

from uuid import UUID

from fastapi import APIRouter, Body, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import require_permission
from app.dependencies import get_db_session
from app.mlops.agent_query import ask_mlops_advisor
from app.mlops.datasets import DatasetService
from app.mlops.deployments import DeploymentService
from app.mlops.evaluation import EvaluationService
from app.mlops.explainability import ExplainabilityService
from app.mlops.monitoring import MonitoringService
from app.mlops.registry import ModelRegistryService
from app.mlops.schemas import (
    DatasetCreate,
    DatasetOut,
    DeploymentCreate,
    DeploymentOut,
    DriftReport,
    ExplanationOut,
    FeedbackCreate,
    FeedbackOut,
    MetricOut,
    ModelCompareOut,
    ModelCreate,
    ModelOut,
    ModelStateUpdate,
    TrainingJobCreate,
    TrainingJobOut,
)
from app.mlops.training import TrainingService

router = APIRouter(prefix="/mlops", tags=["mlops"])


def _serialize_models(models: list) -> list[dict]:
    return [_serialize_model(m) for m in models]


def _serialize_model(model) -> dict:
    return {
        "id": str(model.id),
        "name": model.name,
        "family": model.family,
        "task_type": model.task_type,
        "framework": model.framework,
        "version": model.version,
        "state": model.state,
        "description": model.description,
        "artifact_uri": model.artifact_uri,
        "metrics": model.metrics,
        "hyperparameters": model.hyperparameters,
        "feature_importance": model.feature_importance,
        "input_schema": model.input_schema,
        "output_schema": model.output_schema,
        "evaluation_summary": model.evaluation_summary,
        "parent_version": model.parent_version,
        "training_job_id": str(model.training_job_id) if model.training_job_id else None,
        "dataset_id": str(model.dataset_id) if model.dataset_id else None,
        "created_by": model.created_by,
        "created_at": model.created_at.isoformat() if model.created_at else None,
        "updated_at": model.updated_at.isoformat() if model.updated_at else None,
    }


def _serialize_jobs(jobs: list) -> list[dict]:
    return [_serialize_job(j) for j in jobs]


def _serialize_job(job) -> dict:
    return {
        "id": str(job.id),
        "model_name": job.model_name,
        "algorithm": job.algorithm,
        "dataset_id": str(job.dataset_id) if job.dataset_id else None,
        "status": job.status,
        "hyperparameters": job.hyperparameters,
        "metrics": job.metrics,
        "feature_importance": job.feature_importance,
        "artifact_uri": job.artifact_uri,
        "model_version": job.model_version,
        "error_message": job.error_message,
        "duration_seconds": job.duration_seconds,
        "created_by": job.created_by,
        "started_at": job.started_at.isoformat() if job.started_at else None,
        "finished_at": job.finished_at.isoformat() if job.finished_at else None,
        "created_at": job.created_at.isoformat() if job.created_at else None,
        "updated_at": job.updated_at.isoformat() if job.updated_at else None,
    }


# ------------------------------------------------------------------ models
@router.get("/models", response_model=list[ModelOut])
async def list_models(
    family: str | None = Query(default=None),
    state: str | None = Query(default=None),
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("ml:model:read")),
):
    models = await ModelRegistryService().list(session, family=family, state=state)
    return [_serialize_model(m) for m in models]


@router.post("/models", response_model=ModelOut, status_code=201)
async def register_model(
    payload: ModelCreate,
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("ml:model:write")),
):
    model = await ModelRegistryService().register(session, payload)
    return _serialize_model(model)


@router.get("/models/{model_id}", response_model=ModelOut)
async def get_model(
    model_id: UUID,
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("ml:model:read")),
):
    model = await ModelRegistryService().get(session, model_id)
    return _serialize_model(model)


@router.patch("/models/{model_id}/state", response_model=ModelOut)
async def update_model_state(
    model_id: UUID,
    payload: ModelStateUpdate,
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("ml:model:deploy")),
):
    model = await ModelRegistryService().change_state(session, model_id, payload.state)
    return _serialize_model(model)


@router.post("/models/{model_id}/rollback", response_model=ModelOut)
async def rollback_model(
    model_id: UUID,
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("ml:model:deploy")),
):
    model = await ModelRegistryService().rollback(session, model_id)
    return _serialize_model(model)


@router.get("/models/{model_id}/evaluate")
async def evaluate_model(
    model_id: UUID,
    dataset_id: UUID | None = Query(default=None),
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("ml:eval:run")),
):
    return await EvaluationService().evaluate(session, model_id, dataset_id)


@router.post("/models/compare", response_model=ModelCompareOut)
async def compare_models(
    payload: dict = Body(...),
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("ml:eval:run")),
):
    result = await EvaluationService().compare(session, UUID(payload["model_id_a"]), UUID(payload["model_id_b"]))
    return result


# ---------------------------------------------------------------- datasets
@router.get("/datasets", response_model=list[DatasetOut])
async def list_datasets(
    dataset_type: str | None = Query(default=None),
    status: str | None = Query(default=None),
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("ml:dataset:read")),
):
    return await DatasetService().list(session, dataset_type=dataset_type, status=status)


@router.post("/datasets", response_model=DatasetOut, status_code=201)
async def create_dataset(
    payload: DatasetCreate,
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("ml:dataset:write")),
):
    dataset = await DatasetService().create(session, payload)
    return dataset


@router.get("/datasets/{dataset_id}", response_model=DatasetOut)
async def get_dataset(
    dataset_id: UUID,
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("ml:dataset:read")),
):
    return await DatasetService().get(session, dataset_id)


@router.patch("/datasets/{dataset_id}/status", response_model=DatasetOut)
async def update_dataset_status(
    dataset_id: UUID,
    payload: dict = Body(...),
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("ml:dataset:write")),
):
    dataset = await DatasetService().set_status(session, dataset_id, payload["status"])
    return dataset


@router.post("/datasets/{dataset_id}/examples", response_model=DatasetOut)
async def add_dataset_examples(
    dataset_id: UUID,
    payload: dict = Body(...),
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("ml:dataset:write")),
):
    dataset = await DatasetService().add_examples(session, dataset_id, int(payload.get("count", 0)))
    return dataset


# ------------------------------------------------------------- training
@router.get("/training/jobs", response_model=list[TrainingJobOut])
async def list_training_jobs(
    status: str | None = Query(default=None),
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("ml:training:read")),
):
    return _serialize_jobs(await TrainingService().list(session, status=status))


@router.post("/training/jobs", response_model=TrainingJobOut, status_code=201)
async def submit_training_job(
    payload: TrainingJobCreate,
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("ml:training:run")),
):
    return _serialize_job(await TrainingService().submit(session, payload))


@router.get("/training/jobs/{job_id}", response_model=TrainingJobOut)
async def get_training_job(
    job_id: UUID,
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("ml:training:read")),
):
    return _serialize_job(await TrainingService().get(session, job_id))


@router.post("/training/jobs/{job_id}/run", response_model=TrainingJobOut)
async def run_training_job(
    job_id: UUID,
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("ml:training:run")),
):
    job = await TrainingService().run_job(session, job_id)
    return _serialize_job(job)


@router.post("/training/jobs/{job_id}/cancel", response_model=TrainingJobOut)
async def cancel_training_job(
    job_id: UUID,
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("ml:training:run")),
):
    return _serialize_job(await TrainingService().cancel(session, job_id))


# ------------------------------------------------------------ deployments
@router.get("/deployments", response_model=list[DeploymentOut])
async def list_deployments(
    environment: str | None = Query(default=None),
    active_only: bool = Query(default=False),
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("ml:model:read")),
):
    return await DeploymentService().list(session, environment=environment, active_only=active_only)


@router.post("/deployments", response_model=DeploymentOut, status_code=201)
async def create_deployment(
    payload: DeploymentCreate,
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("ml:model:deploy")),
):
    return await DeploymentService().deploy(session, payload)


@router.post("/deployments/{deployment_id}/deactivate", response_model=DeploymentOut)
async def deactivate_deployment(
    deployment_id: UUID,
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("ml:model:deploy")),
):
    return await DeploymentService().deactivate(session, deployment_id)


@router.get("/deployments/resolve")
async def resolve_deployment(
    family: str = Query(...),
    routing_key: str | None = Query(default=None),
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("ml:model:read")),
):
    return await DeploymentService().resolve_model(session, family, routing_key)


# -------------------------------------------------------------- monitoring
@router.get("/monitoring/models/{model_id}", response_model=dict)
async def model_monitoring_status(
    model_id: UUID,
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("ml:metrics:read")),
):
    service = MonitoringService()
    model = await service.get_model(session, model_id)
    statuses = await service.latest_status(session, model_id)
    return {"model_id": str(model_id), "model_version": model.version, "metrics": statuses}


@router.post("/monitoring/models/{model_id}/check", response_model=DriftReport)
async def run_drift_check(
    model_id: UUID,
    payload: dict = Body(default_factory=dict),
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("ml:metrics:read")),
):
    service = MonitoringService()
    model = await service.get_model(session, model_id)
    report = await service.check_model(
        session,
        model,
        current_features=payload.get("features"),
        current_class_freq=payload.get("class_frequencies"),
        current_accuracy=payload.get("accuracy"),
        baseline_latency_ms=payload.get("baseline_latency_ms"),
    )
    return report


@router.post("/monitoring/inferences")
async def record_inference(
    payload: dict = Body(...),
    _: None = Depends(require_permission("ml:metrics:read")),
):
    """Record a live inference sample (latency/error) into the rolling window."""
    model_id = UUID(payload["model_id"])
    MonitoringService().record_inference(
        model_id,
        float(payload.get("latency_ms", 0.0)),
        bool(payload.get("success", True)),
    )
    return {"recorded": True, "model_id": str(model_id)}


@router.get("/monitoring/models/{model_id}/history", response_model=list[MetricOut])
async def monitoring_history(
    model_id: UUID,
    metric_type: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("ml:metrics:read")),
):
    return await MonitoringService().history(session, model_id, metric_type=metric_type, limit=limit)


# --------------------------------------------------------------- feedback
@router.post("/feedback", response_model=FeedbackOut, status_code=201)
async def create_feedback(
    payload: FeedbackCreate,
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("ml:feedback:write")),
):
    from app.models.mlops import PredictionFeedback

    feedback = PredictionFeedback(
        model_id=payload.model_id,
        model_version=payload.model_version,
        prediction_id=payload.prediction_id,
        rating=payload.rating,
        is_correct=payload.is_correct,
        comment=payload.comment,
    )
    session.add(feedback)
    await session.flush()
    return feedback


@router.get("/feedback", response_model=list[FeedbackOut])
async def list_feedback(
    model_id: UUID | None = Query(default=None),
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("ml:feedback:read")),
):
    from sqlalchemy import select

    from app.models.mlops import PredictionFeedback

    stmt = select(PredictionFeedback).order_by(PredictionFeedback.created_at.desc()).limit(200)
    if model_id:
        stmt = select(PredictionFeedback).where(PredictionFeedback.model_id == model_id).order_by(
            PredictionFeedback.created_at.desc()).limit(200)
    return list((await session.execute(stmt)).scalars().all())


# ---------------------------------------------------------- explainability
@router.post("/explain", response_model=ExplanationOut, status_code=201)
async def create_explanation(
    payload: dict = Body(...),
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("ml:model:read")),
):
    service = ExplainabilityService()
    model = await ModelRegistryService().get(session, UUID(payload["model_id"]))
    record = await service.explain(
        session,
        model,
        prediction_input=payload.get("input"),
        prediction_output=payload.get("output"),
        prediction_id=payload.get("prediction_id"),
    )
    return record


@router.get("/explanations", response_model=list[ExplanationOut])
async def list_explanations(
    model_id: UUID | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("ml:model:read")),
):
    return await ExplainabilityService().history(session, model_id=model_id, limit=limit)


@router.get("/explanations/{explanation_id}", response_model=ExplanationOut)
async def get_explanation(
    explanation_id: UUID,
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("ml:model:read")),
):
    return await ExplainabilityService().get(session, explanation_id)


# ------------------------------------------------------------------ agent
@router.post("/agent/query")
async def mlops_agent_query(
    payload: dict = Body(...),
    session: AsyncSession = Depends(get_db_session),
    _: None = Depends(require_permission("ml:model:read")),
):
    """Natural-language query for the MLOps advisor agent."""
    result = await ask_mlops_advisor(payload.get("message", ""))
    return {
        "message": payload.get("message", ""),
        "response": result.get("response") if result else None,
        "mode": result.get("mode") if result else None,
    }
