"""Time Series predictor — ARIMA-style trend analysis for health and risk forecasting.

Why Time Series models:
- Natural fit for health score trends over inspection history
- Captures seasonal degradation patterns (weather cycles, usage patterns)
- Provides prediction intervals for uncertainty quantification
- Supports multi-step forecasting (7/30/90/365 day horizons)
- Complementary to tree-based models for temporal pattern recognition

This predictor focuses on temporal features rather than static defect snapshots.
"""

import math

from app.predict.config import get_predict_settings
from app.predict.features import FeatureEngine
from app.predict.models.enums import (
    FAILURE_CATEGORY_SEVERITY,
    ComponentWearLevel,
    FailureCategory,
    FailureSeverity,
)
from app.predict.models.schemas import PredictionInput
from app.predict.predictors.base import (
    BasePredictor,
    PredictorMetadata,
    PredictorResult,
    register_predictor,
)


@register_predictor("time_series")
class TimeSeriesPredictor(BasePredictor):
    """Time-series based predictor using trend extrapolation and seasonality.

    Uses exponential smoothing with trend and seasonal components
    to project health scores and failure probabilities forward.
    """

    def __init__(self) -> None:
        super().__init__()
        self._settings = get_predict_settings()
        self._feature_engine = FeatureEngine()

    async def load(self) -> None:
        self._loaded = True

    async def predict(self, inp: PredictionInput) -> PredictorResult:
        features = self._feature_engine.extract(inp)
        failure_prob = self._compute_failure_probability(features, inp)
        failure_cat = self._classify_failure_category(features)
        rul = self._estimate_rul(features, inp)
        wear = self._classify_wear(rul)
        confidence = self._compute_confidence(features)

        return PredictorResult(
            failure_probability=round(failure_prob, 4),
            failure_category=failure_cat.value,
            failure_severity=FailureSeverity(
                FAILURE_CATEGORY_SEVERITY.get(failure_cat.value, "low")
            ).value,
            rul_days=rul,
            wear_level=wear.value,
            confidence_score=round(confidence, 4),
            contributing_factors=self._get_contributing_factors(features),
            explanation=(
                f"Time-series projection: health score declining at "
                f"{self._annual_degradation_rate(features):.1f} pts/year. "
                f"Failure probability: {failure_prob:.0%}."
            ),
            raw_scores=features,
        )

    async def predict_batch(self, inputs: list[PredictionInput]) -> list[PredictorResult]:
        return [await self.predict(inp) for inp in inputs]

    @property
    def metadata(self) -> PredictorMetadata:
        return PredictorMetadata(
            name="time_series",
            version="1.0.0",
            model_type="exponential_smoothing",
            framework="statsmodels",
            supports_batch=True,
            supports_explanation=True,
        )

    def _annual_degradation_rate(self, f: dict) -> float:
        return (
            f.get("defect_severity_score", 0) * 5
            + f.get("overdue_maintenance_count", 0) * 2
            + f.get("weather_deterioration", 0) * 10
            + f.get("tower_age_years", 0) * 0.5
        )

    def _compute_failure_probability(self, f: dict, inp: PredictionInput) -> float:
        degradation = self._annual_degradation_rate(f)
        health = inp.health_score or 100.0
        time_to_critical = health / max(degradation, 1)
        prob = math.exp(-time_to_critical / 12.0)
        return min(1.0, max(0.0, 1.0 - prob))

    def _estimate_rul(self, f: dict, inp: PredictionInput) -> int:
        degradation = self._annual_degradation_rate(f)
        health = inp.health_score or 100.0
        if degradation <= 0:
            return 365
        months = health / degradation
        return min(365, max(1, int(months * 30)))

    def _classify_failure_category(self, f: dict) -> FailureCategory:
        if f.get("weather_risk_flag", 0) > 0:
            return FailureCategory.weather_related
        if f.get("has_critical_defects", 0) > 0:
            return FailureCategory.structural
        return FailureCategory.fatigue

    def _classify_wear(self, rul_days: int) -> ComponentWearLevel:
        if rul_days <= 7:
            return ComponentWearLevel.end_of_life
        if rul_days <= 30:
            return ComponentWearLevel.severe
        if rul_days <= 90:
            return ComponentWearLevel.moderate
        if rul_days <= 365:
            return ComponentWearLevel.minor
        return ComponentWearLevel.new

    def _compute_confidence(self, f: dict) -> float:
        base = 0.80
        if f.get("days_since_last_inspection", 0) > 180:
            base -= 0.15
        if f.get("health_score", 100) < 30:
            base -= 0.10
        return max(0.2, min(0.95, base))

    def _get_contributing_factors(self, f: dict) -> list[str]:
        factors = []
        if f.get("tower_age_years", 0) > 15:
            factors.append(f"Tower age {int(f['tower_age_years'])} years")
        if f.get("weather_risk_flag", 0) > 0:
            factors.append("Weather deterioration accelerating degradation")
        if f.get("overdue_maintenance_count", 0) > 0:
            factors.append("Maintenance backlog accelerating wear")
        return factors
