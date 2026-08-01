"""Predictor factory — creates predictor instances by registered name."""

from app.predict.config import get_predict_settings
from app.predict.predictors.base import PREDICTOR_REGISTRY, BasePredictor


class PredictorFactory:
    """Factory for creating predictor instances.

    Usage:
        predictor = PredictorFactory.create("lightgbm")
        predictor = PredictorFactory.create()  # Uses config default
    """

    @staticmethod
    def create(name: str | None = None) -> BasePredictor:
        settings = get_predict_settings()
        predictor_name = name or settings.predictor_type

        cls = PREDICTOR_REGISTRY.get(predictor_name)
        if cls is None:
            available = list(PREDICTOR_REGISTRY.keys())
            msg = f"Unknown predictor '{predictor_name}'. Available: {available}"
            raise ValueError(msg)
        return cls()

    @staticmethod
    def list_available() -> list[str]:
        return list(PREDICTOR_REGISTRY.keys())


def get_predictor(name: str | None = None) -> BasePredictor:
    """Convenience function — get a predictor by name or default."""
    return PredictorFactory.create(name)
