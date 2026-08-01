"""Predictive Maintenance Intelligence Engine — failure prediction, RUL, recommendations."""

from app.predict.api import router as predict_router
from app.predict.config import PredictSettings, get_predict_settings
from app.predict.engine import PredictEngine
from app.predict.explanation.explainer import PredictionExplainer
from app.predict.failure.engine import FailurePredictionEngine
from app.predict.features import FeatureEngine
from app.predict.forecast.health import HealthForecaster
from app.predict.forecast.risk import RiskForecaster
from app.predict.impact.analyzer import ImpactAnalyzer
from app.predict.models.enums import (
    FailureCategory,
    FailureSeverity,
    MaintenancePriority,
    PredictionType,
)
from app.predict.models.schemas import (
    BusinessImpact,
    ComponentPrediction,
    FailurePrediction,
    FleetPredictionResult,
    HealthForecast,
    MaintenanceRecommendation,
    PredictConfigResponse,
    RiskForecast,
    RULPrediction,
)
from app.predict.predictors.base import BasePredictor
from app.predict.predictors.statistical import StatisticalPredictor
from app.predict.recommendation.engine import RecommendationEngine
from app.predict.rul.estimator import RULEstimator

__all__ = [
    "BasePredictor",
    "BusinessImpact",
    "ComponentPrediction",
    "FailureCategory",
    "FailurePrediction",
    "FailurePredictionEngine",
    "FailureSeverity",
    "FeatureEngine",
    "FleetPredictionResult",
    "HealthForecast",
    "HealthForecaster",
    "ImpactAnalyzer",
    "MaintenancePriority",
    "MaintenanceRecommendation",
    "PredictConfigResponse",
    "PredictEngine",
    "PredictSettings",
    "PredictionExplainer",
    "PredictionType",
    "RULEstimator",
    "RULPrediction",
    "RecommendationEngine",
    "RiskForecast",
    "RiskForecaster",
    "StatisticalPredictor",
    "get_predict_settings",
    "predict_router",
]
