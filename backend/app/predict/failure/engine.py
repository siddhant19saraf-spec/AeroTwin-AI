"""Failure Prediction Engine — estimates failure probability, category, and severity.

Uses the configured predictor (statistical/ML) and wraps results
in the FailurePrediction schema with confidence scoring and explanations.
"""

from dataclasses import dataclass
from datetime import date, timedelta

from app.predict.config import get_predict_settings
from app.predict.models.enums import FailureCategory, FailureSeverity
from app.predict.models.schemas import FailurePrediction, PredictionInput
from app.predict.predictors.factory import PredictorFactory


@dataclass
class FailurePredictionResult:
    probability: float
    category: FailureCategory
    severity: FailureSeverity
    window_start: date
    window_end: date
    confidence: float
    contributing_factors: list[str]
    explanation: str


class FailurePredictionEngine:
    """Predicts when, how, and with what severity a component may fail."""

    def __init__(self) -> None:
        self._settings = get_predict_settings()
        self._predictor = PredictorFactory.create()

    async def predict(self, inp: PredictionInput, component: str) -> FailurePrediction:
        result = await self._predictor.predict(inp)
        today = date.today()
        window_start = today + timedelta(days=max(0, result.rul_days - 7))
        window_end = today + timedelta(days=result.rul_days + 7)

        return FailurePrediction(
            component=component,
            failure_category=FailureCategory(result.failure_category),
            failure_severity=FailureSeverity(result.failure_severity),
            probability=result.failure_probability,
            expected_failure_window_start=window_start,
            expected_failure_window_end=window_end,
            confidence_score=result.confidence_score,
            contributing_factors=result.contributing_factors,
            explanation=result.explanation,
        )

    async def predict_batch(self, inputs: list[tuple[PredictionInput, str]]) -> list[FailurePrediction]:
        return [await self.predict(inp, comp) for inp, comp in inputs]
