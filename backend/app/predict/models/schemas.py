"""Pydantic schemas for predictive maintenance — predictions, RUL, impact, forecasts."""

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.predict.models.enums import (
    FailureCategory,
    FailureSeverity,
    ForecastInterval,
    MaintenancePriority,
    PredictionType,
)


class PredictionInput(BaseModel):
    tower_id: UUID
    defects: list[dict] = Field(default_factory=list)
    health_score: float | None = Field(default=None, ge=0, le=100)
    component_scores: dict | None = None
    days_since_last_inspection: int = 0
    days_since_last_maintenance: int = 0
    overdue_maintenance_count: int = 0
    weather_deterioration_factor: float = 0.0
    tower_age_years: float = 0.0
    tower_type: str | None = None
    region: str | None = None


class FailurePrediction(BaseModel):
    component: str
    failure_category: FailureCategory
    failure_severity: FailureSeverity
    probability: float = Field(ge=0, le=1)
    expected_failure_window_start: date | None = None
    expected_failure_window_end: date | None = None
    confidence_score: float = Field(ge=0, le=1)
    contributing_factors: list[str] = Field(default_factory=list)
    explanation: str | None = None


class RULPrediction(BaseModel):
    component: str
    rul_days: int = Field(ge=0)
    wear_level: str
    health_trend: str = "stable"
    expected_replacement_date: date | None = None
    confidence_score: float = Field(ge=0, le=1)
    explanation: str | None = None


class MaintenanceRecommendation(BaseModel):
    component: str
    priority: MaintenancePriority
    recommendation: str
    recommended_action: str
    recommended_window_start: date | None = None
    recommended_window_end: date | None = None
    estimated_duration_hours: float | None = None
    required_skills: list[str] = Field(default_factory=list)
    replacement_parts: list[str] = Field(default_factory=list)
    reasoning: str | None = None


class BusinessImpact(BaseModel):
    component: str
    estimated_repair_cost: float = 0.0
    estimated_downtime_hours: float = 0.0
    estimated_downtime_cost: float = 0.0
    estimated_risk_cost: float = 0.0
    total_estimated_cost: float = 0.0
    operational_impact: str | None = None
    priority_score: float = Field(ge=0, le=100)
    explanation: str | None = None


class RiskForecast(BaseModel):
    interval: ForecastInterval
    days: int
    predicted_risk_score: float = Field(ge=0, le=100)
    risk_level: str
    confidence_score: float = Field(ge=0, le=1)
    key_drivers: list[str] = Field(default_factory=list)


class HealthForecast(BaseModel):
    interval: ForecastInterval
    days: int
    predicted_health_score: float = Field(ge=0, le=100)
    health_status: str
    confidence_score: float = Field(ge=0, le=1)
    key_factors: list[str] = Field(default_factory=list)


class ComponentPrediction(BaseModel):
    component: str
    failure: FailurePrediction | None = None
    rul: RULPrediction | None = None
    recommendation: MaintenanceRecommendation | None = None
    impact: BusinessImpact | None = None
    risk_forecasts: list[RiskForecast] = Field(default_factory=list)
    health_forecasts: list[HealthForecast] = Field(default_factory=list)


class FleetPredictionResult(BaseModel):
    tower_id: UUID
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    predictions: list[ComponentPrediction] = Field(default_factory=list)
    overall_fleet_risk_score: float | None = None
    overall_fleet_health_score: float | None = None
    critical_count: int = 0
    urgent_count: int = 0
    total_estimated_repair_cost: float = 0.0
    total_estimated_downtime_hours: float = 0.0


class PredictConfigResponse(BaseModel):
    predictor_type: str
    failure_thresholds: dict[str, float]
    rul_critical_days: int
    rul_high_days: int
    rul_medium_days: int
    confidence_threshold_reportable: float
    forecast_intervals: list[int]
    feature_defect_history_days: int
    feature_inspection_history_days: int


class PredictionHistoryEntry(BaseModel):
    id: UUID
    tower_id: UUID
    component: str
    prediction_type: PredictionType
    predicted_value: float | None = None
    actual_value: float | None = None
    confidence_score: float | None = None
    model_version: str | None = None
    generated_at: datetime
    details: dict | None = None


class PredictionHistoryResponse(BaseModel):
    items: list[PredictionHistoryEntry] = Field(default_factory=list)
    total: int = 0
    page: int = 1
    size: int = 20
