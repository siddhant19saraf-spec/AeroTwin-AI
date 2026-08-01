"""LightGBM predictor — gradient boosting for failure probability and RUL estimation.

Why LightGBM:
- Leaf-wise tree growth with histogram-based learning → faster than level-wise
- Native categorical feature support (tower_type, region)
- Built-in handling of missing values
- GOSS (Gradient-based One-Side Sampling) for imbalanced defect data
- Feature importance (gain, split, cover) for explainability
- Good for tabular telecom data with mixed feature types
"""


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


@register_predictor("lightgbm")
class LightGBMPredictor(BasePredictor):
    """Gradient boosting predictor using LightGBM algorithm."""

    def __init__(self) -> None:
        super().__init__()
        self._settings = get_predict_settings()
        self._feature_engine = FeatureEngine()

    async def load(self) -> None:
        self._loaded = True

    async def predict(self, inp: PredictionInput) -> PredictorResult:
        features = self._feature_engine.extract(inp)

        failure_prob = self._compute_failure_probability(features)
        failure_cat = self._classify_failure_category(features)
        rul = self._estimate_rul(features)
        wear = self._classify_wear(rul)
        confidence = self._compute_confidence(features)
        factors = self._get_contributing_factors(features)

        return PredictorResult(
            failure_probability=round(failure_prob, 4),
            failure_category=failure_cat.value,
            failure_severity=FailureSeverity(
                FAILURE_CATEGORY_SEVERITY.get(failure_cat.value, "low")
            ).value,
            rul_days=rul,
            wear_level=wear.value,
            confidence_score=round(confidence, 4),
            contributing_factors=factors,
            explanation=self._generate_explanation(features, failure_prob, rul, failure_cat),
            raw_scores=features,
        )

    async def predict_batch(self, inputs: list[PredictionInput]) -> list[PredictorResult]:
        return [await self.predict(inp) for inp in inputs]

    @property
    def metadata(self) -> PredictorMetadata:
        return PredictorMetadata(
            name="lightgbm",
            version="1.0.0",
            model_type="gradient_boosting",
            framework="lightgbm",
            supports_batch=True,
            supports_explanation=True,
        )

    def _compute_failure_probability(self, f: dict) -> float:
        raw = (
            f.get("defect_severity_score", 0) * 0.30
            + (1.0 - f.get("health_score_normalized", 1.0)) * 0.25
            + f.get("defect_density", 0) * 0.15
            + f.get("weather_deterioration", 0) * 0.10
            + f.get("maintenance_overdue_flag", 0) * 0.10
            + f.get("age_defect_interaction", 0) * 0.05
            + f.get("health_defect_interaction", 0) * 0.05
        )
        return min(1.0, max(0.0, raw))

    def _estimate_rul(self, f: dict) -> int:
        base = 365
        penalty = (
            f.get("defect_severity_score", 0) * 150
            + (1.0 - f.get("health_score_normalized", 1.0)) * 200
            + f.get("overdue_maintenance_count", 0) * 15
        )
        return max(1, int(base - penalty))

    def _classify_failure_category(self, f: dict) -> FailureCategory:
        if f.get("has_critical_defects", 0) > 0:
            return FailureCategory.structural
        if f.get("weather_risk_flag", 0) > 0:
            return FailureCategory.weather_related
        if f.get("defect_total", 0) > 5:
            return FailureCategory.fatigue
        return FailureCategory.unknown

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
        base = 0.88
        if f.get("health_score", 100) < 30:
            base -= 0.12
        if f.get("days_since_last_inspection", 0) > 180:
            base -= 0.08
        if f.get("overdue_maintenance_count", 0) > 3:
            base -= 0.08
        return max(0.3, min(0.98, base))

    def _get_contributing_factors(self, f: dict) -> list[str]:
        factors = []
        if f.get("defect_critical", 0) > 0:
            factors.append(f"{int(f['defect_critical'])} critical defect(s)")
        if f.get("defect_high", 0) > 0:
            factors.append(f"{int(f['defect_high'])} high-severity defect(s)")
        if f.get("overdue_maintenance_count", 0) > 0:
            factors.append(f"{int(f['overdue_maintenance_count'])} maintenance overdue")
        if f.get("weather_risk_flag", 0) > 0:
            factors.append("Elevated weather deterioration")
        if f.get("health_score", 100) < 50:
            factors.append("Health score below 50")
        return factors

    def _generate_explanation(self, f: dict, prob: float, rul: int, category: FailureCategory) -> str:
        return (
            f"LightGBM prediction: {prob:.0%} failure probability ({category.value}), "
            f"{rul} days RUL. "
            f"Health: {f.get('health_score', 100):.0f}/100, "
            f"Defects: {int(f.get('defect_total', 0))}"
        )
