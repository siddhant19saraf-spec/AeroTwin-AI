"""Explainability service — confidence, feature importance, reasoning.

Produces and persists ModelExplanation records for predictions, capturing
the model version, confidence, top contributing features, and human-readable
reasoning derived from feature importance and prediction output.
"""

from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import AppException
from app.models.mlops import MLModel, ModelExplanation


class ExplainabilityService:
    """Persists and retrieves per-prediction explanation records."""

    async def explain(
        self,
        session: AsyncSession,
        model: MLModel,
        prediction_input: dict[str, Any] | None,
        prediction_output: dict[str, Any] | None,
        prediction_id: str | None = None,
    ) -> ModelExplanation:
        confidence = self._extract_confidence(prediction_output)
        importance = self._importance_map(model)
        reasoning = self._build_reasoning(model, importance, prediction_output, confidence)
        record = ModelExplanation(
            model_id=model.id,
            model_version=model.version,
            prediction_id=prediction_id,
            confidence=confidence,
            feature_importance=importance,
            reasoning=reasoning,
            input_snapshot=prediction_input,
            prediction_output=prediction_output,
        )
        session.add(record)
        await session.flush()
        return record

    @staticmethod
    def _extract_confidence(prediction_output: dict[str, Any] | None) -> float | None:
        if not prediction_output:
            return None
        for key in ("confidence", "probability", "confidence_score", "score"):
            value = prediction_output.get(key)
            if isinstance(value, (int, float)):
                return round(min(max(float(value), 0.0), 1.0), 4)
        if isinstance(prediction_output.get("probabilities"), dict):
            values = [v for v in prediction_output["probabilities"].values() if isinstance(v, (int, float))]
            if values:
                return round(min(max(max(values), 0.0), 1.0), 4)
        return None

    @staticmethod
    def _importance_map(model: MLModel) -> dict[str, float]:
        items = model.feature_importance or []
        if not items:
            return {}
        return {str(item.get("feature", f"feature_{i}")): round(float(item.get("importance", 0.0)), 4)
                for i, item in enumerate(items)}

    def _build_reasoning(
        self,
        model: MLModel,
        importance: dict[str, float],
        prediction_output: dict[str, Any] | None,
        confidence: float | None,
    ) -> str:
        top = sorted(importance.items(), key=lambda kv: kv[1], reverse=True)[:3]
        parts = [f"Model '{model.name}' (v{model.version})"]
        if top:
            features = ", ".join(f"{name} ({weight:.2f})" for name, weight in top)
            parts.append(f"top contributing features: {features}")
        if confidence is not None:
            parts.append(f"prediction confidence {confidence:.2%}")
        if prediction_output:
            label = None
            for key in ("prediction", "label", "class", "failure_risk"):
                if key in prediction_output:
                    label = prediction_output[key]
                    break
            if label is not None:
                parts.append(f"predicted outcome '{label}'")
        return ". ".join(parts) + "."

    async def history(self, session: AsyncSession, model_id: UUID | None = None, limit: int = 50) -> list[ModelExplanation]:
        stmt = select(ModelExplanation)
        if model_id:
            stmt = stmt.where(ModelExplanation.model_id == model_id)
        stmt = stmt.order_by(ModelExplanation.created_at.desc()).limit(min(max(limit, 1), 200))
        return list((await session.execute(stmt)).scalars().all())

    async def get(self, session: AsyncSession, explanation_id: UUID) -> ModelExplanation:
        record = await session.get(ModelExplanation, explanation_id)
        if not record:
            raise AppException(status_code=404, code="ML_EXPLANATION_NOT_FOUND", detail="Explanation not found.")
        return record
