"""Maintenance Recommendation Engine — generates actionable maintenance prescriptions.

Recommendations are based on:
- Failure probability and severity
- RUL estimate and wear level
- Health score and trend
- Overdue maintenance count
- Predefined rules and best practices

Output includes priority, action, window, required skills, and parts.
"""

from dataclasses import dataclass
from datetime import date, timedelta

from app.predict.config import get_predict_settings
from app.predict.models.enums import (
    MaintenancePriority,
)
from app.predict.models.schemas import (
    MaintenanceRecommendation,
    PredictionInput,
)


@dataclass
class RecommendationResult:
    priority: MaintenancePriority
    action: str
    window_start: date
    window_end: date
    duration_hours: float
    skills: list[str]
    parts: list[str]
    reasoning: str


RECOMMENDATION_RULES: dict[str, dict] = {
    "critical": {
        "priority": MaintenancePriority.immediate,
        "action": "Emergency shutdown and immediate repair",
        "duration_hours": 8.0,
        "skills": ["structural_engineer", "safety_technician"],
        "parts": ["replacement_components"],
    },
    "high": {
        "priority": MaintenancePriority.urgent,
        "action": "Schedule urgent repair within 7 days",
        "duration_hours": 4.0,
        "skills": ["maintenance_technician", "inspector"],
        "parts": ["repair_kit"],
    },
    "medium": {
        "priority": MaintenancePriority.scheduled,
        "action": "Schedule preventive maintenance within 30 days",
        "duration_hours": 2.0,
        "skills": ["maintenance_technician"],
        "parts": ["standard_tools"],
    },
    "low": {
        "priority": MaintenancePriority.planned,
        "action": "Include in next planned maintenance cycle",
        "duration_hours": 1.0,
        "skills": ["inspector"],
        "parts": [],
    },
}

WEAR_RECOMMENDATIONS: dict[str, dict] = {
    "end_of_life": {
        "priority": MaintenancePriority.immediate,
        "action": "Replace component immediately",
        "duration_hours": 6.0,
    },
    "severe": {
        "priority": MaintenancePriority.urgent,
        "action": "Schedule component replacement within 14 days",
        "duration_hours": 4.0,
    },
    "moderate": {
        "priority": MaintenancePriority.scheduled,
        "action": "Plan component refurbishment within 60 days",
        "duration_hours": 3.0,
    },
    "minor": {
        "priority": MaintenancePriority.planned,
        "action": "Monitor during next routine inspection",
        "duration_hours": 1.0,
    },
}


class RecommendationEngine:
    """Generates maintenance recommendations based on prediction results."""

    def __init__(self) -> None:
        self._settings = get_predict_settings()

    async def recommend(
        self,
        inp: PredictionInput,
        component: str,
        failure_probability: float = 0.0,
        severity: str = "low",
        rul_days: int = 365,
        wear_level: str = "new",
    ) -> MaintenanceRecommendation:
        today = date.today()

        priority, action, duration = self._determine_action(
            failure_probability, severity, wear_level,
        )

        window_start, window_end = self._compute_window(priority, today)

        skills, parts = self._get_resources(priority, severity, wear_level)

        reasoning = self._generate_reasoning(
            component, failure_probability, severity, rul_days, wear_level, priority,
        )

        return MaintenanceRecommendation(
            component=component,
            priority=priority,
            recommendation=action,
            recommended_action=action,
            recommended_window_start=window_start,
            recommended_window_end=window_end,
            estimated_duration_hours=duration,
            required_skills=skills,
            replacement_parts=parts,
            reasoning=reasoning,
        )

    def _determine_action(
        self, probability: float, severity: str, wear_level: str,
    ) -> tuple[MaintenancePriority, str, float]:
        if probability >= self._settings.failure_probability_threshold_critical:
            rule = RECOMMENDATION_RULES["critical"]
            return rule["priority"], rule["action"], rule["duration_hours"]

        if severity in ("critical", "high") or wear_level in ("end_of_life", "severe"):
            wear_rule = WEAR_RECOMMENDATIONS.get(wear_level, RECOMMENDATION_RULES["high"])
            return (
                wear_rule["priority"],
                wear_rule["action"],
                wear_rule["duration_hours"],
            )

        if probability >= self._settings.failure_probability_threshold_high:
            rule = RECOMMENDATION_RULES["high"]
            return rule["priority"], rule["action"], rule["duration_hours"]

        if probability >= self._settings.failure_probability_threshold_medium:
            rule = RECOMMENDATION_RULES["medium"]
            return rule["priority"], rule["action"], rule["duration_hours"]

        rule = RECOMMENDATION_RULES["low"]
        return rule["priority"], rule["action"], rule["duration_hours"]

    def _compute_window(self, priority: MaintenancePriority, today: date) -> tuple[date, date]:
        windows = {
            MaintenancePriority.immediate: (0, 1),
            MaintenancePriority.urgent: (1, 7),
            MaintenancePriority.scheduled: (7, 30),
            MaintenancePriority.planned: (30, 90),
            MaintenancePriority.monitor: (90, 180),
        }
        start_offset, end_offset = windows.get(priority, (30, 90))
        return today + timedelta(days=start_offset), today + timedelta(days=end_offset)

    def _get_resources(self, priority: MaintenancePriority, severity: str, wear_level: str) -> tuple[list[str], list[str]]:
        if priority == MaintenancePriority.immediate:
            return ["structural_engineer", "safety_technician", "maintenance_lead"], ["replacement_kit", "structural_repair"]
        if priority == MaintenancePriority.urgent:
            return ["maintenance_technician", "inspector"], ["repair_kit", "fasteners"]
        if priority == MaintenancePriority.scheduled:
            return ["maintenance_technician"], ["standard_tools", "cleaning_kit"]
        return ["inspector"], []

    def _generate_reasoning(
        self, component: str, probability: float, severity: str,
        rul_days: int, wear_level: str, priority: MaintenancePriority,
    ) -> str:
        return (
            f"Component '{component}' has failure probability {probability:.0%} "
            f"({severity} severity) with {rul_days} days RUL "
            f"({wear_level} wear level). "
            f"Priority: {priority.value}. "
            f"Recommended action based on risk assessment and industry best practices."
        )
