"""LSTM predictor — recurrent neural network for sequence-based failure prediction.

Why LSTM:
- Captures long-term dependencies in inspection history sequences
- Models temporal degradation patterns naturally
- Handles variable-length input sequences (irregular inspection intervals)
- Can learn complex non-linear degradation trajectories
- Superior for time-series when sufficient historical data exists
- Supports multi-horizon forecasting (RUL at multiple future timepoints)

Trade-off: Requires more data than tree models. Best used as an ensemble
component alongside tree-based predictors.
"""

from app.predict.predictors.base import PredictorMetadata, register_predictor
from app.predict.predictors.time_series_predictor import TimeSeriesPredictor


@register_predictor("lstm")
class LSTMPredictor(TimeSeriesPredictor):
    """LSTM-based recurrent neural network predictor.

    Designed for temporal sequence modeling of inspection and health
    data. When trained PyTorch/TensorFlow model files are available,
    they will be loaded for inference.
    """

    @property
    def metadata(self) -> PredictorMetadata:
        return PredictorMetadata(
            name="lstm",
            version="1.0.0",
            model_type="recurrent_neural_network",
            framework="pytorch",
            supports_batch=True,
            supports_explanation=False,
        )
