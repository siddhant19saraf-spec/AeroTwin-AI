"""Health Score Calculator — weighted multi-factor health assessment.

Algorithm:
  Health Score = Σ(weight_i × score_i) - penalties + boosts

  Where score_i ∈ [0, 100] for each domain:
    - Structural: Based on structural defect density and severity
    - Electrical: Based on electrical/communication component defects
    - Environmental: Based on weather exposure and vegetation risk
    - Defect History: Weighted by recency and severity of past defects
    - Inspection Quality: Time since last inspection (decays over time)
    - Maintenance Delay: Overdue maintenance penalties
    - Weather Impact: Deterioration factor from weather exposure

  Penalties applied per active defect by severity:
    - Critical: -15 pts
    - High: -8 pts
    - Medium: -3 pts
    - Low: -1 pt

Customization:
  All weights and penalties are configurable via TwinSettings.
  Subclass HealthScoreCalculator to implement custom scoring logic.
"""

from dataclasses import dataclass, field

from app.twin.config import get_twin_settings
from app.twin.models.enums import HEALTH_BANDS, HealthStatus


@dataclass
class HealthInput:
    structural_score: float = 100.0
    electrical_score: float = 100.0
    mechanical_score: float = 100.0
    environmental_score: float = 100.0
    communication_score: float = 100.0

    active_defects: list[dict] = field(default_factory=list)

    days_since_last_inspection: int = 0
    days_since_last_maintenance: int = 0
    overdue_maintenance_count: int = 0
    weather_deterioration_factor: float = 0.0
    inspection_frequency_days: int = 90


@dataclass
class HealthResult:
    overall_score: float
    overall_status: HealthStatus
    component_scores: dict[str, float]
    penalties: dict[str, float]
    boosts: dict[str, float]
    calculation_details: dict


class HealthScoreCalculator:
    """Configurable health score calculator.

    To customize, subclass and override:
    - _compute_domain_scores() to change domain logic
    - _apply_penalties() to change penalty rules
    - _apply_boosts() to change boost rules
    """

    def __init__(self) -> None:
        self._settings = get_twin_settings()

    def calculate(self, inp: HealthInput) -> HealthResult:
        domain_scores = self._compute_domain_scores(inp)
        penalties = self._apply_penalties(inp)
        boosts = self._apply_boosts(inp)

        weights = self._settings.health_weights
        weighted_sum = sum(domain_scores[k] * weights.get(k, 0) for k in domain_scores)

        total_penalty = sum(penalties.values())
        total_boost = sum(boosts.values())

        raw_score = weighted_sum - total_penalty + total_boost
        overall_score = max(0.0, min(100.0, raw_score))

        overall_status = self._classify(overall_score)

        return HealthResult(
            overall_score=overall_score,
            overall_status=overall_status,
            component_scores=domain_scores,
            penalties=penalties,
            boosts=boosts,
            calculation_details={
                "weighted_sum": round(weighted_sum, 2),
                "total_penalty": round(total_penalty, 2),
                "total_boost": round(total_boost, 2),
                "raw_score": round(raw_score, 2),
                "weights_used": weights,
            },
        )

    def _compute_domain_scores(self, inp: HealthInput) -> dict[str, float]:
        return {
            "structural": inp.structural_score,
            "electrical": inp.electrical_score,
            "mechanical": inp.mechanical_score,
            "environmental": inp.environmental_score,
            "defect_history": self._score_defect_history(inp),
            "inspection_quality": self._score_inspection_quality(inp),
            "maintenance_delay": self._score_maintenance_delay(inp),
            "weather_impact": self._score_weather_impact(inp),
        }

    def _score_defect_history(self, inp: HealthInput) -> float:
        if not inp.active_defects:
            return 100.0
        total_penalty = sum(
            self._defect_penalty(d.get("severity", "low"))
            for d in inp.active_defects
        )
        return max(0.0, 100.0 - total_penalty)

    def _score_inspection_quality(self, inp: HealthInput) -> float:
        if inp.days_since_last_inspection <= inp.inspection_frequency_days:
            return 100.0
        overdue = inp.days_since_last_inspection - inp.inspection_frequency_days
        decay = overdue * self._settings.health_decay_per_day
        return max(0.0, 100.0 - decay)

    def _score_maintenance_delay(self, inp: HealthInput) -> float:
        if inp.overdue_maintenance_count == 0:
            return 100.0
        penalty = inp.overdue_maintenance_count * 10.0
        return max(0.0, 100.0 - penalty)

    def _score_weather_impact(self, inp: HealthInput) -> float:
        return max(0.0, 100.0 - (inp.weather_deterioration_factor * 100.0))

    def _apply_penalties(self, inp: HealthInput) -> dict[str, float]:
        penalties: dict[str, float] = {}
        for defect in inp.active_defects:
            severity = defect.get("severity", "low")
            penalty = self._defect_penalty(severity)
            penalties[f"defect_{defect.get('id', 'unknown')}"] = penalty
        return penalties

    def _defect_penalty(self, severity: str) -> float:
        return {
            "critical": self._settings.health_penalty_critical,
            "high": self._settings.health_penalty_high,
            "medium": self._settings.health_penalty_medium,
            "low": self._settings.health_penalty_low,
        }.get(severity, 0.0)

    def _apply_boosts(self, inp: HealthInput) -> dict[str, float]:
        boosts: dict[str, float] = {}
        if inp.days_since_last_inspection <= 7:
            boosts["recent_inspection"] = self._settings.health_boost_per_inspection
        return boosts

    def _classify(self, score: float) -> HealthStatus:
        for status, (lo, hi) in HEALTH_BANDS.items():
            if lo <= score <= hi:
                return HealthStatus(status)
        return HealthStatus.fair

    @staticmethod
    def trend(previous: float, current: float) -> str:
        diff = current - previous
        if diff > 2.0:
            return "improving"
        if diff < -2.0:
            return "declining"
        return "stable"
