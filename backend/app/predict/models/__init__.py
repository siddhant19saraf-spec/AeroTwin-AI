"""Predictive maintenance data models — enums and Pydantic schemas."""

from app.predict.models.enums import (
    ComponentWearLevel,
    FailureCategory,
    FailureSeverity,
    ForecastInterval,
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
    PredictionHistoryResponse,
    PredictionInput,
    RiskForecast,
    RULPrediction,
)

__all__ = [
    "BusinessImpact",
    "ComponentPrediction",
    "ComponentWearLevel",
    "FailureCategory",
    "FailurePrediction",
    "FailureSeverity",
    "FleetPredictionResult",
    "ForecastInterval",
    "HealthForecast",
    "MaintenancePriority",
    "MaintenanceRecommendation",
    "PredictConfigResponse",
    "PredictionHistoryResponse",
    "PredictionInput",
    "PredictionType",
    "RULPrediction",
    "RiskForecast",
]
