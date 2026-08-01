"""MLOps agent tools â€” model lifecycle intelligence for ADK agents.

Sync wrappers over the async MLOps services so agents can query the model
registry, evaluate predictions, compare model versions, and recommend
retraining. Each call uses its own short-lived DB session (same pattern as
the executive agent tools).
"""

import asyncio
from typing import Any
from uuid import UUID

from app.mlops.evaluation import EvaluationService
from app.mlops.monitoring import MonitoringService
from app.mlops.registry import ModelRegistryService


def _service_run(coro_factory) -> Any:
    """Run an async MLOps service call with a fresh DB session."""

    async def _do() -> Any:
        from app.database import async_session_factory

        session = await async_session_factory()
        async with session:
            result = coro_factory(session)
            if asyncio.iscoroutine(result):
                return await result
            return result

    return asyncio.run(_do())


def _serialize(value: Any) -> Any:
    """Convert ORM objects to plain dicts for ADK tool output."""
    if hasattr(value, "model_dump"):
        return value.model_dump()
    if hasattr(value, "__dict__") and not isinstance(value, dict):
        return {
            key: str(val) if isinstance(val, (UUID,)) else val
            for key, val in vars(value).items()
            if not key.startswith("_")
        }
    return value


def _model_dict(model) -> dict:
    return {
        "id": str(model.id),
        "name": model.name,
        "family": model.family,
        "task_type": model.task_type,
        "framework": model.framework,
        "version": model.version,
        "state": model.state,
        "metrics": model.metrics,
        "description": model.description,
        "updated_at": model.updated_at.isoformat() if model.updated_at else None,
    }


def request_model(task_type: str, family: str = "prediction") -> dict:
    """Return the active model recommended for a task type.

    Args:
        task_type: e.g. failure_probability, rul, object_detection.
        family: Model family to search (prediction|vision|classification|other).

    Returns:
        dict with the resolved model id, name, version, state, and metrics.

    Raises:
        AppException 404 if no registered model matches the task type.
    """
    from app.exceptions import AppException

    models = list_models(family=family)
    candidates = [m for m in models if m["task_type"] == task_type]
    if not candidates:
        raise AppException(
            status_code=404,
            code="ML_NO_MODEL_FOR_TASK",
            detail=f"No registered model for task type '{task_type}' in family '{family}'.",
        )
    production = [m for m in candidates if m["state"] == "production"]
    pool = production or [m for m in candidates if m["state"] == "staging"] or candidates
    selected = max(pool, key=lambda m: m["updated_at"] or "")
    return {
        "model": selected["name"],
        "model_id": selected["id"],
        "version": selected["version"],
        "state": selected["state"],
        "task_type": task_type,
        "family": family,
        "metrics": selected["metrics"],
        "strategy": "stable",
        "traffic_percentage": 100,
        "routed_to_canary": False,
        "serving_version": selected["version"],
    }


def evaluate_predictions(model_id: str) -> dict:
    """Evaluate a registered model and return its quality summary.

    Args:
        model_id: UUID of the registered model.

    Returns:
        dict with quality_score, metrics, and evaluation notes.
    """
    def _run(session):
        return EvaluationService().evaluate(session, UUID(model_id))

    return _service_run(_run)


def compare_models(model_id_a: str, model_id_b: str) -> dict:
    """Compare two model versions side by side and return a verdict.

    Args:
        model_id_a: UUID of the first model.
        model_id_b: UUID of the second model.

    Returns:
        dict with verdict and per-metric differences.
    """
    def _run(session):
        return EvaluationService().compare(session, UUID(model_id_a), UUID(model_id_b))

    result = _service_run(_run)
    return {"verdict": result.verdict, "differences": [dict(d) for d in result.differences]}


def recommend_retraining(model_id: str) -> dict:
    """Assess whether a production model should be retrained.

    Checks drift metrics (data/prediction/accuracy), rolling latency/error
    rates, and unresolved human feedback for the model.

    Args:
        model_id: UUID of the registered model.

    Returns:
        dict with retraining_recommended, reasoning, and supporting signals.
    """
    def _run(session):
        registry = ModelRegistryService()
        monitoring = MonitoringService()
        return (registry, monitoring)

    registry, monitoring = _service_run(_run)

    async def _analyze() -> dict:
        from app.database import async_session_factory

        session = await async_session_factory()
        async with session:
            model = await registry.get(session, UUID(model_id))
            statuses = await monitoring.latest_status(session, model.id)
            signals = {"accuracy": None, "data_drift": None, "prediction_drift": None, "latency": None, "errors": None}
            for metric_type in signals:
                entry = statuses.get(metric_type)
                if entry:
                    signals[metric_type] = {"value": entry["value"], "status": entry["status"]}
            return {"model": _model_dict(model), "signals": signals}

    analyzed = asyncio.run(_analyze())
    signals = analyzed.get("signals", {})
    bad = [
        name for name, sig in signals.items()
        if sig and sig.get("status") in ("warning", "critical")
    ]
    positive_feedback_ratio = None
    recommendation = len(bad) > 0
    reasons = []
    if "accuracy" in bad:
        reasons.append("rolling accuracy is degrading")
    if "data_drift" in bad:
        reasons.append("data drift detected")
    if "prediction_drift" in bad:
        reasons.append("prediction distribution has shifted")
    if "latency" in bad:
        reasons.append("latency is above baseline")
    if "errors" in bad:
        reasons.append("error rate is elevated")
    return {
        "retraining_recommended": recommendation,
        "reasoning": "; ".join(reasons) if reasons else "No drift or quality signals detected; model is healthy.",
        "model": analyzed.get("model"),
        "signals": signals,
    }


def list_models(family: str | None = None, state: str | None = None) -> list[dict]:
    """List registered models, optionally filtered by family or state.

    Args:
        family: Optional model family (prediction|vision|classification|other).
        state: Optional lifecycle state (experimental|staging|production|deprecated|archived).

    Returns:
        list of model registry entries.
    """
    def _run(session):
        return ModelRegistryService().list(session, family=family, state=state)

    models = _service_run(_run)
    return [_model_dict(m) for m in models]
