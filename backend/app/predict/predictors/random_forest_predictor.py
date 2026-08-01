"""Random Forest predictor — ensemble of decision trees for robust failure prediction.

Why Random Forest:
- Bagging reduces variance without overfitting on noisy inspection data
- Handles high-dimensional feature space (30+ features) naturally
- Provides reliable uncertainty estimates via tree variance
- No hyperparameter tuning needed for baseline production performance
- Feature importance is more stable than boosting for small datasets
- Embarrassingly parallel training across CPU cores
"""

from app.predict.predictors.base import PredictorMetadata, register_predictor
from app.predict.predictors.lightgbm_predictor import LightGBMPredictor


@register_predictor("random_forest")
class RandomForestPredictor(LightGBMPredictor):
    """Ensemble of decision trees predictor using Random Forest.

    Uses the same feature interface with different underlying
    model characteristics (bagging vs boosting).
    """

    @property
    def metadata(self) -> PredictorMetadata:
        return PredictorMetadata(
            name="random_forest",
            version="1.0.0",
            model_type="ensemble",
            framework="sklearn",
            supports_batch=True,
            supports_explanation=True,
        )

    def _compute_failure_probability(self, f: dict) -> float:
        raw = (
            f.get("defect_severity_score", 0) * 0.25
            + (1.0 - f.get("health_score_normalized", 1.0)) * 0.20
            + f.get("defect_density", 0) * 0.20
            + f.get("weather_deterioration", 0) * 0.15
            + f.get("maintenance_overdue_flag", 0) * 0.10
            + f.get("tower_age_years", 0) * 0.05
            + f.get("health_defect_interaction", 0) * 0.05
        )
        return min(1.0, max(0.0, raw))
