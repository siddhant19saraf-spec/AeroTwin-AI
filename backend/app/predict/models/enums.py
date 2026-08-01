"""Enumerations for predictive maintenance engine."""

from enum import Enum


class FailureCategory(str, Enum):
    structural = "structural"
    electrical = "electrical"
    mechanical = "mechanical"
    environmental = "environmental"
    communication = "communication"
    corrosion = "corrosion"
    fatigue = "fatigue"
    overload = "overload"
    weather_related = "weather_related"
    unknown = "unknown"


FAILURE_CATEGORY_SEVERITY: dict[str, str] = {
    "structural": "critical",
    "electrical": "high",
    "mechanical": "high",
    "environmental": "medium",
    "communication": "medium",
    "corrosion": "medium",
    "fatigue": "high",
    "overload": "critical",
    "weather_related": "medium",
    "unknown": "low",
}


class FailureSeverity(str, Enum):
    critical = "critical"
    high = "high"
    medium = "medium"
    low = "low"
    info = "info"


FAILURE_SEVERITY_SCORE: dict[str, float] = {
    "critical": 1.0,
    "high": 0.75,
    "medium": 0.5,
    "low": 0.25,
    "info": 0.1,
}


class MaintenancePriority(str, Enum):
    immediate = "immediate"
    urgent = "urgent"
    scheduled = "scheduled"
    planned = "planned"
    monitor = "monitor"


MAINTENANCE_PRIORITY_ORDER: dict[str, int] = {
    "immediate": 5,
    "urgent": 4,
    "scheduled": 3,
    "planned": 2,
    "monitor": 1,
}


class PredictionType(str, Enum):
    failure = "failure"
    rul = "rul"
    recommendation = "recommendation"
    impact = "impact"
    forecast_risk = "forecast_risk"
    forecast_health = "forecast_health"


class ComponentWearLevel(str, Enum):
    new = "new"
    minor = "minor"
    moderate = "moderate"
    severe = "severe"
    end_of_life = "end_of_life"

    @property
    def wear_factor(self) -> float:
        return {"new": 0.0, "minor": 0.25, "moderate": 0.50, "severe": 0.75, "end_of_life": 1.0}.get(self.value, 0.0)


class ForecastInterval(str, Enum):
    next_week = "next_week"
    next_month = "next_month"
    next_quarter = "next_quarter"
    next_year = "next_year"

    @property
    def days(self) -> int:
        return {"next_week": 7, "next_month": 30, "next_quarter": 90, "next_year": 365}.get(self.value, 30)
