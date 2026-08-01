"""Risk Calculator — multi-factor risk assessment with configurable weights.

Risk Levels:
  - Critical (80-100): Immediate action required. Active critical defects,
    health score < 25, or multiple high-severity issues.
  - High (60-79): Urgent attention needed. High-severity defects present,
    health declining, or maintenance overdue.
  - Medium (40-59): Monitor closely. Moderate defects, fair health.
  - Low (20-39): Routine monitoring. Minor or no defects, good health.
  - Negligible (0-19): Minimal risk. Excellent health, no active issues.

Risk Score Formula:
  risk = severity_weight * severity_score
       + density_weight * defect_density
       + health_weight * (100 - health_score) / 100
       + maintenance_weight * maintenance_risk
       + weather_weight * weather_risk

All weights configurable via TwinSettings.
"""

from dataclasses import dataclass, field

from app.twin.config import get_twin_settings
from app.twin.models.enums import RiskLevel


@dataclass
class RiskInput:
    active_defects: list[dict] = field(default_factory=list)
    health_score: float = 100.0
    days_since_last_maintenance: int = 0
    overdue_maintenance_count: int = 0
    weather_risk_score: float = 0.0
    twin_age_days: int = 0


@dataclass
class RiskResult:
    risk_score: float
    risk_level: RiskLevel
    factors: dict[str, float]
    contributing_issues: list[str]
    top_risks: list[str]


class RiskCalculator:
    """Configurable risk calculator for infrastructure asset assessment.

    To customize, subclass and override:
    - _compute_severity_score() for custom severity logic
    - _compute_defect_density() for custom density calculation
    """

    def __init__(self) -> None:
        self._settings = get_twin_settings()

    def calculate(self, inp: RiskInput) -> RiskResult:
        weights = self._settings.risk_weights
        severity_score = self._compute_severity_score(inp)
        defect_density = self._compute_defect_density(inp)
        health_risk = (100.0 - inp.health_score) / 100.0
        maintenance_risk = self._compute_maintenance_risk(inp)
        weather_risk = inp.weather_risk_score

        factors = {
            "severity": round(severity_score, 4),
            "defect_density": round(defect_density, 4),
            "health_risk": round(health_risk, 4),
            "maintenance_risk": round(maintenance_risk, 4),
            "weather_risk": round(weather_risk, 4),
        }

        raw_score = (
            weights["severity"] * severity_score
            + weights["density"] * defect_density
            + weights["health"] * health_risk
            + weights["maintenance_delay"] * maintenance_risk
            + weights["weather"] * weather_risk
        )

        risk_score = min(100.0, max(0.0, raw_score * 100.0))
        risk_level = self._classify(risk_score)

        issues = self._identify_issues(inp, factors)
        top_risks = self._identify_top_risks(inp)

        return RiskResult(
            risk_score=round(risk_score, 2),
            risk_level=risk_level,
            factors=factors,
            contributing_issues=issues,
            top_risks=top_risks,
        )

    def _compute_severity_score(self, inp: RiskInput) -> float:
        if not inp.active_defects:
            return 0.0
        severity_weights = {"critical": 1.0, "high": 0.7, "medium": 0.4, "low": 0.15}
        total = 0.0
        for d in inp.active_defects:
            sev = d.get("severity", "low")
            total += severity_weights.get(sev, 0.1) * d.get("confidence", 0.5)
        return min(1.0, total / len(inp.active_defects))

    def _compute_defect_density(self, inp: RiskInput) -> float:
        if not inp.active_defects:
            return 0.0
        count = len(inp.active_defects)
        critical_count = sum(1 for d in inp.active_defects if d.get("severity") == "critical")
        density = (count * 0.05) + (critical_count * 0.1)
        return min(1.0, density)

    def _compute_maintenance_risk(self, inp: RiskInput) -> float:
        if inp.overdue_maintenance_count == 0 and inp.days_since_last_maintenance < 30:
            return 0.0
        overdue_factor = inp.overdue_maintenance_count * 0.2
        time_factor = min(1.0, inp.days_since_last_maintenance / 365.0)
        return min(1.0, overdue_factor + time_factor * 0.5)

    def _classify(self, score: float) -> RiskLevel:
        if score >= self._settings.risk_threshold_critical:
            return RiskLevel.critical
        if score >= self._settings.risk_threshold_high:
            return RiskLevel.high
        if score >= self._settings.risk_threshold_medium:
            return RiskLevel.medium
        if score >= self._settings.risk_threshold_low:
            return RiskLevel.low
        return RiskLevel.negligible

    def _identify_issues(self, inp: RiskInput, factors: dict) -> list[str]:
        issues = []
        if any(d.get("severity") == "critical" for d in inp.active_defects):
            issues.append("Critical defects present")
        if any(d.get("severity") == "high" for d in inp.active_defects):
            issues.append("High-severity defects present")
        if inp.health_score < 25:
            issues.append("Health score critically low")
        if inp.health_score < 50:
            issues.append("Health score below 50")
        if inp.overdue_maintenance_count > 0:
            issues.append(f"{inp.overdue_maintenance_count} maintenance tasks overdue")
        if inp.weather_risk_score > 0.5:
            issues.append("Elevated weather risk")
        if inp.days_since_last_maintenance > 180:
            issues.append("No maintenance in over 6 months")
        return issues

    def _identify_top_risks(self, inp: RiskInput) -> list[str]:
        risks = []
        for d in inp.active_defects:
            sev = d.get("severity", "low")
            dtype = d.get("defect_type", "unknown")
            if sev in ("critical", "high"):
                risks.append(f"{sev.title()} risk: {dtype}")
        risks = risks[:5]
        if not risks:
            risks.append("No significant risks identified")
        return risks
