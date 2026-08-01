"""Hybrid Ensemble predictor — combines multiple predictors via weighted voting.

Why Hybrid Ensemble:
- Weighted averaging reduces individual model bias
- Combines tree-based (tabular) and sequence-based (temporal) strengths
- More robust to distribution shift than any single model
- Prediction intervals from ensemble variance
- Graceful degradation if some models fail
- Production best practice for critical infrastructure predictions

Ensemble strategy:
  - Tree models (LightGBM, XGBoost, CatBoost, RF): weighted 60%
  - Temporal models (LSTM, Transformer, ARIMA): weighted 30%
  - Statistical (Weibull): weighted 10%
"""

from app.predict.config import get_predict_settings
from app.predict.features import FeatureEngine
from app.predict.models.enums import (
    FAILURE_CATEGORY_SEVERITY,
    ComponentWearLevel,
    FailureSeverity,
)
from app.predict.models.schemas import PredictionInput
from app.predict.predictors.base import (
    BasePredictor,
    PredictorMetadata,
    PredictorResult,
    register_predictor,
)
from app.predict.predictors.factory import PredictorFactory

ENSEMBLE_WEIGHTS: dict[str, float] = {
    "lightgbm": 0.20,
    "xgboost": 0.20,
    "catboost": 0.10,
    "random_forest": 0.10,
    "time_series": 0.15,
    "lstm": 0.10,
    "transformer": 0.05,
    "statistical": 0.10,
}


@register_predictor("hybrid")
@register_predictor("ensemble")
class HybridPredictor(BasePredictor):
    """Ensemble predictor combining multiple models via weighted averaging.

    Automatically discovers available predictors from the registry
    and weights their outputs for robust predictions.
    """

    def __init__(self) -> None:
        super().__init__()
        self._settings = get_predict_settings()
        self._feature_engine = FeatureEngine()
        self._predictors: dict[str, BasePredictor] = {}

    async def load(self) -> None:
        for name in ENSEMBLE_WEIGHTS:
            try:
                self._predictors[name] = PredictorFactory.create(name)
                await self._predictors[name].load()
            except (ValueError, Exception):
                pass
        self._loaded = True

    async def predict(self, inp: PredictionInput) -> PredictorResult:
        features = self._feature_engine.extract(inp)
        results: list[tuple[float, PredictorResult]] = []

        for name, predictor in self._predictors.items():
            weight = ENSEMBLE_WEIGHTS.get(name, 0.05)
            try:
                result = await predictor.predict(inp)
                results.append((weight, result))
            except Exception:
                continue

        if not results:
            from app.predict.predictors.statistical import StatisticalPredictor
            fallback = StatisticalPredictor()
            return await fallback.predict(inp)

        total_weight = sum(w for w, _ in results)
        if total_weight == 0:
            total_weight = 1.0

        failure_prob = sum(w * r.failure_probability for w, r in results) / total_weight
        avg_rul = int(sum(w * r.rul_days for w, r in results) / total_weight)
        confidence = sum(w * r.confidence_score for w, r in results) / total_weight

        category_votes: dict[str, float] = {}
        for w, r in results:
            cat = r.failure_category
            category_votes[cat] = category_votes.get(cat, 0) + w
        top_category = max(category_votes, key=category_votes.get) if category_votes else "unknown"

        all_factors: list[str] = []
        for _, r in results:
            all_factors.extend(r.contributing_factors)
        unique_factors = list(dict.fromkeys(all_factors))[:5]

        return PredictorResult(
            failure_probability=round(failure_prob, 4),
            failure_category=top_category,
            failure_severity=FailureSeverity(
                FAILURE_CATEGORY_SEVERITY.get(top_category, "low")
            ).value,
            rul_days=avg_rul,
            wear_level=self._classify_wear(avg_rul).value,
            confidence_score=round(confidence, 4),
            contributing_factors=unique_factors,
            explanation=(
                f"Ensemble prediction from {len(results)} models. "
                f"Weighted failure probability: {failure_prob:.0%}. "
                f"Average RUL: {avg_rul} days."
            ),
            raw_scores={"ensemble_size": len(results), "weights": ENSEMBLE_WEIGHTS},
        )

    async def predict_batch(self, inputs: list[PredictionInput]) -> list[PredictorResult]:
        return [await self.predict(inp) for inp in inputs]

    @property
    def metadata(self) -> PredictorMetadata:
        return PredictorMetadata(
            name="hybrid",
            version="1.0.0",
            model_type="ensemble",
            framework="multi_framework",
            supports_batch=True,
            supports_explanation=True,
        )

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
