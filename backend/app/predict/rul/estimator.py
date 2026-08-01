"""Remaining Useful Life Estimator — predicts days to failure for each component.

Uses the configured predictor and maps its RUL output to a structured
RULPrediction with wear level, health trend, and replacement date.
"""

from dataclasses import dataclass
from datetime import date, timedelta

from app.predict.config import get_predict_settings
from app.predict.models.enums import ComponentWearLevel
from app.predict.models.schemas import PredictionInput, RULPrediction
from app.predict.predictors.factory import PredictorFactory


@dataclass
class RULEstimationResult:
    rul_days: int
    wear_level: ComponentWearLevel
    health_trend: str
    expected_replacement_date: date
    confidence: float
    explanation: str


class RULEstimator:
    """Estimates remaining useful life for tower components.

    Delegates to the configured predictor (statistical or ML).
    """

    def __init__(self) -> None:
        self._settings = get_predict_settings()
        self._predictor = PredictorFactory.create()

    async def estimate(self, inp: PredictionInput, component: str) -> RULPrediction:
        result = await self._predictor.predict(inp)
        today = date.today()
        replacement_date = today + timedelta(days=result.rul_days)

        return RULPrediction(
            component=component,
            rul_days=result.rul_days,
            wear_level=result.wear_level,
            health_trend=self._compute_health_trend(inp),
            expected_replacement_date=replacement_date,
            confidence_score=result.confidence_score,
            explanation=result.explanation,
        )

    async def estimate_batch(self, inputs: list[tuple[PredictionInput, str]]) -> list[RULPrediction]:
        return [await self.estimate(inp, comp) for inp, comp in inputs]

    def _compute_health_trend(self, inp: PredictionInput) -> str:
        cs = inp.component_scores or {}
        if not cs:
            return "stable"
        scores = list(cs.values())
        if len(scores) < 2:
            return "stable"
        trend = scores[-1] - scores[0]
        if trend > 5:
            return "improving"
        if trend < -5:
            return "declining"
        return "stable"
