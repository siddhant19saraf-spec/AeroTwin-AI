"""Abstract base predictor — defines the interface for all prediction models.

Design is model-agnostic. To add a new model (LightGBM, XGBoost, LSTM, etc.):
1. Subclass BasePredictor
2. Register with @register_predictor('model_name')
3. Implement predict_failure(), predict_rul(), etc.

No API changes needed. Training is handled separately in app.predict.training.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from app.predict.models.schemas import PredictionInput


@dataclass
class PredictorMetadata:
    name: str
    version: str
    model_type: str
    framework: str
    supports_batch: bool = False
    supports_explanation: bool = True


@dataclass
class PredictorResult:
    failure_probability: float = 0.0
    failure_category: str = "unknown"
    failure_severity: str = "low"
    rul_days: int = 365
    wear_level: str = "new"
    confidence_score: float = 0.0
    contributing_factors: list[str] = field(default_factory=list)
    explanation: str | None = None
    raw_scores: dict | None = None


PREDICTOR_REGISTRY: dict[str, type["BasePredictor"]] = {}


def register_predictor(name: str) -> callable:
    """Decorator to register a predictor class in the global registry."""
    def wrapper(cls: type["BasePredictor"]) -> type["BasePredictor"]:
        PREDICTOR_REGISTRY[name] = cls
        return cls
    return wrapper


class BasePredictor(ABC):
    """Abstract base for all predictors. Subclass for each model type."""

    def __init__(self) -> None:
        self._model: object | None = None
        self._loaded: bool = False

    @abstractmethod
    async def load(self) -> None:
        """Load the model from storage. Called once at startup."""

    @abstractmethod
    async def predict(self, inp: PredictionInput) -> PredictorResult:
        """Run prediction for a single tower/component."""

    @abstractmethod
    async def predict_batch(self, inputs: list[PredictionInput]) -> list[PredictorResult]:
        """Run prediction for multiple towers/components."""

    @property
    @abstractmethod
    def metadata(self) -> PredictorMetadata:
        """Return predictor metadata."""

    @property
    def is_loaded(self) -> bool:
        return self._loaded

    async def ensure_loaded(self) -> None:
        if not self._loaded:
            await self.load()
