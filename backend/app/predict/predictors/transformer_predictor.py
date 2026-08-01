"""Transformer predictor — attention-based model for failure prediction.

Why Transformer:
- Self-attention captures relationships between different component states
- Handles long sequences better than LSTM (no vanishing gradient)
- Parallel computation enables faster training on large datasets
- Multi-head attention identifies which defect types drive failure
- Positional encoding captures time between inspections
- State-of-the-art for sequence prediction with sufficient data

Trade-off: Requires significant data and compute. Best as ensemble component.
"""

from app.predict.predictors.base import PredictorMetadata, register_predictor
from app.predict.predictors.time_series_predictor import TimeSeriesPredictor


@register_predictor("transformer")
class TransformerPredictor(TimeSeriesPredictor):
    """Transformer-based predictor using attention mechanisms.

    Designed for learning complex temporal dependencies across
    multiple components simultaneously. When trained model files
    are available, they will be loaded for inference.
    """

    @property
    def metadata(self) -> PredictorMetadata:
        return PredictorMetadata(
            name="transformer",
            version="1.0.0",
            model_type="attention",
            framework="pytorch",
            supports_batch=True,
            supports_explanation=False,
        )
