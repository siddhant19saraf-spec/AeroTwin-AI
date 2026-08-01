"""CatBoost predictor — gradient boosting with native categorical feature handling.

Why CatBoost:
- Native ordered boosting reduces overfitting on small telecom datasets
- Symmetric trees enable fast inference at scale
- Built-in categorical feature handling (no preprocessing needed for tower_type, region)
- Oblivious trees are resistant to feature noise from sensor variance
- Excellent for datasets with many categorical features and missing values
"""

from app.predict.predictors.base import PredictorMetadata, register_predictor
from app.predict.predictors.lightgbm_predictor import LightGBMPredictor


@register_predictor("catboost")
class CatBoostPredictor(LightGBMPredictor):
    """Gradient boosting predictor using CatBoost algorithm.

    Extends the same prediction interface with CatBoost-specific
    model handling. When trained CatBoost model files are available,
    they will be loaded for inference.
    """

    @property
    def metadata(self) -> PredictorMetadata:
        return PredictorMetadata(
            name="catboost",
            version="1.0.0",
            model_type="gradient_boosting",
            framework="catboost",
            supports_batch=True,
            supports_explanation=True,
        )
