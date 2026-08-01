"""Business Impact Analyzer — estimates repair cost, downtime, and operational impact.

Cost model:
  - Repair cost = duration_hours * labor_rate_per_hour + parts_cost
  - Downtime cost = downtime_hours * downtime_cost_per_hour
  - Risk cost = total * risk_cost_factor
  - Total = repair + downtime + risk

All rates configurable via PredictSettings.
"""

from dataclasses import dataclass

from app.predict.config import get_predict_settings
from app.predict.models.enums import (
    FAILURE_SEVERITY_SCORE,
    MaintenancePriority,
)
from app.predict.models.schemas import BusinessImpact, PredictionInput


@dataclass
class ImpactResult:
    repair_cost: float
    downtime_hours: float
    downtime_cost: float
    risk_cost: float
    total_cost: float
    operational_impact: str
    priority_score: float
    explanation: str


PART_COST_MAP: dict[str, float] = {
    "structural": 5000.0,
    "electrical": 2000.0,
    "mechanical": 1500.0,
    "antenna": 3000.0,
    "cable": 800.0,
    "insulator": 1200.0,
    "fastener": 200.0,
    "foundation": 8000.0,
    "lighting": 500.0,
    "vegetation": 300.0,
    "other": 1000.0,
}


class ImpactAnalyzer:
    """Analyzes business impact of predicted failures and recommended maintenance."""

    def __init__(self) -> None:
        self._settings = get_predict_settings()

    async def analyze(
        self,
        inp: PredictionInput,
        component: str,
        failure_probability: float = 0.0,
        severity: str = "low",
        rul_days: int = 365,
        priority: MaintenancePriority = MaintenancePriority.monitor,
        estimated_duration_hours: float = 1.0,
    ) -> BusinessImpact:
        downtime_hours = self._estimate_downtime(severity, priority, failure_probability)
        parts_cost = PART_COST_MAP.get(component, PART_COST_MAP["other"])

        repair_cost = estimated_duration_hours * self._settings.impact_repair_cost_per_hour + parts_cost
        downtime_cost = downtime_hours * self._settings.impact_downtime_cost_per_hour
        risk_cost = (repair_cost + downtime_cost) * self._settings.impact_risk_cost_factor
        total_cost = repair_cost + downtime_cost + risk_cost

        priority_score = self._compute_priority_score(failure_probability, severity, rul_days)
        operational_impact = self._classify_operational_impact(severity, priority_score)
        explanation = self._generate_explanation(component, repair_cost, downtime_hours, total_cost, severity)

        return BusinessImpact(
            component=component,
            estimated_repair_cost=round(repair_cost, 2),
            estimated_downtime_hours=round(downtime_hours, 1),
            estimated_downtime_cost=round(downtime_cost, 2),
            estimated_risk_cost=round(risk_cost, 2),
            total_estimated_cost=round(total_cost, 2),
            operational_impact=operational_impact,
            priority_score=round(priority_score, 2),
            explanation=explanation,
        )

    async def analyze_batch(
        self,
        inputs: list[tuple[PredictionInput, str, float, str, int, MaintenancePriority, float]],
    ) -> list[BusinessImpact]:
        return [await self.analyze(inp, comp, prob, sev, rul, pri, dur) for inp, comp, prob, sev, rul, pri, dur in inputs]

    def _estimate_downtime(self, severity: str, priority: MaintenancePriority, probability: float) -> float:
        if severity == "critical" or priority in (MaintenancePriority.immediate,):
            return 48.0
        if severity == "high" or priority == MaintenancePriority.urgent:
            return 24.0
        if severity == "medium":
            return 8.0
        return 2.0

    def _compute_priority_score(self, probability: float, severity: str, rul_days: int) -> float:
        sev_score = FAILURE_SEVERITY_SCORE.get(severity, 0.25)
        prob_factor = probability
        rul_factor = max(0.0, 1.0 - rul_days / 365.0)
        raw = (sev_score * 0.4 + prob_factor * 0.35 + rul_factor * 0.25) * 100.0
        return max(0.0, min(100.0, raw))

    def _classify_operational_impact(self, severity: str, priority_score: float) -> str:
        if severity == "critical" or priority_score >= 80:
            return "Severe operational disruption expected. Immediate action required."
        if severity == "high" or priority_score >= 60:
            return "Significant operational impact. Schedule urgent repair."
        if priority_score >= 40:
            return "Moderate operational impact. Plan maintenance within normal cycle."
        return "Minimal operational impact. Continue routine monitoring."

    def _generate_explanation(self, component: str, repair_cost: float, downtime: float, total: float, severity: str) -> str:
        return (
            f"Estimated total cost for '{component}': ${total:,.0f} "
            f"(repair: ${repair_cost:,.0f}, downtime: {downtime:.0f}h). "
            f"Severity: {severity}. "
            f"Cost includes labor, parts, downtime, and risk premium."
        )
