"""Evaluation service — metric evaluation and model comparison."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import AppException
from app.mlops.registry import ModelRegistryService
from app.mlops.schemas import ModelCompareOut
from app.models.mlops import MLModel

WEIGHTED_METRICS = ("accuracy", "f1", "precision", "recall", "roc_auc", "mcc")


class EvaluationService:
    """Evaluates model metrics and produces side-by-side comparisons."""

    def __init__(self) -> None:
        self._registry = ModelRegistryService()

    async def evaluate(self, session: AsyncSession, model_id: UUID, dataset_id: UUID | None = None) -> dict:
        model = await self._registry.get(session, model_id)
        metrics = dict(model.metrics or {})
        summary = {
            "model_id": str(model.id),
            "model_name": model.name,
            "model_version": model.version,
            "metrics": metrics,
            "dataset_id": str(dataset_id) if dataset_id else None,
            "quality_score": self._quality_score(metrics),
            "notes": [],
        }
        if not metrics:
            summary["notes"].append("No evaluation metrics recorded for this model version.")
        model.evaluation_summary = summary
        await session.flush()
        return summary

    async def compare(self, session: AsyncSession, model_a_id: UUID, model_b_id: UUID) -> ModelCompareOut:
        if model_a_id == model_b_id:
            raise AppException(status_code=400, code="ML_SAME_MODEL", detail="Cannot compare a model with itself.")
        a = await self._registry.get(session, model_a_id)
        b = await self._registry.get(session, model_b_id)
        metrics_a = a.metrics or {}
        metrics_b = b.metrics or {}
        keys = sorted(set(metrics_a) | set(metrics_b))
        differences: list[dict] = []
        for key in keys:
            va = metrics_a.get(key)
            vb = metrics_b.get(key)
            if not isinstance(va, (int, float)) or not isinstance(vb, (int, float)):
                continue
            if abs(float(va) - float(vb)) < 1e-9:
                continue
            direction = "higher" if float(va) > float(vb) else "lower"
            differences.append(
                {
                    "metric": key,
                    "a_value": va,
                    "b_value": vb,
                    "a_relative": direction,
                }
            )
        score_a = self._quality_score(metrics_a)
        score_b = self._quality_score(metrics_b)
        if score_a > score_b:
            verdict = f"Model {a.name}:{a.version} outperforms {b.name}:{b.version} (quality {score_a:.3f} vs {score_b:.3f})."
        elif score_b > score_a:
            verdict = f"Model {b.name}:{b.version} outperforms {a.name}:{a.version} (quality {score_b:.3f} vs {score_a:.3f})."
        else:
            verdict = f"Models are comparable (quality {score_a:.3f} each)."
        return ModelCompareOut(
            model_id_a=a.id,
            model_id_b=b.id,
            verdict=verdict,
            differences=differences,
        )

    @staticmethod
    def _quality_score(metrics: dict) -> float:
        scores = [float(metrics[k]) for k in WEIGHTED_METRICS if isinstance(metrics.get(k), (int, float))]
        if not scores:
            return 0.0
        return round(sum(scores) / len(scores), 4)

    async def list_evaluated(self, session: AsyncSession) -> list[MLModel]:
        stmt = select(MLModel).where(MLModel.evaluation_summary.is_not(None)).order_by(MLModel.updated_at.desc())
        return list((await session.execute(stmt)).scalars().all())
