"""Feature engineering — transforms raw inputs into feature vectors for ML models.

Extracts features from:
- Defect history (counts by severity, recency, density)
- Health scores (current, trend, components)
- Maintenance history (overdue count, days since last)
- Weather data (deterioration factor)
- Tower metadata (age, type, region)
- Inspection history (frequency, recency, severity trend)

Outputs are dicts consumable by any ML model (LightGBM, XGBoost, etc.)
"""

from app.predict.config import get_predict_settings
from app.predict.models.schemas import PredictionInput


class FeatureEngine:
    """Transforms PredictionInput into feature vectors.

    To add new features:
        1. Add a _extract_<feature>() method
        2. Call it from extract()
    """

    def __init__(self) -> None:
        self._settings = get_predict_settings()

    def extract(self, inp: PredictionInput) -> dict[str, float]:
        return {
            **self._defect_features(inp),
            **self._health_features(inp),
            **self._maintenance_features(inp),
            **self._weather_features(inp),
            **self._tower_features(inp),
            **self._interaction_features(inp),
        }

    def extract_batch(self, inputs: list[PredictionInput]) -> list[dict[str, float]]:
        return [self.extract(inp) for inp in inputs]

    def _defect_features(self, inp: PredictionInput) -> dict[str, float]:
        defects = inp.defects
        total = len(defects)
        critical = sum(1 for d in defects if d.get("severity") == "critical")
        high = sum(1 for d in defects if d.get("severity") == "high")
        medium = sum(1 for d in defects if d.get("severity") == "medium")
        low = sum(1 for d in defects if d.get("severity") == "low")
        avg_conf = sum(d.get("confidence_score", 0.5) for d in defects) / max(total, 1)

        unique_components = len(set(d.get("component", "other") for d in defects))

        return {
            "defect_total": float(total),
            "defect_critical": float(critical),
            "defect_high": float(high),
            "defect_medium": float(medium),
            "defect_low": float(low),
            "defect_severity_score": float(critical * 4 + high * 3 + medium * 2 + low * 1) / max(total, 1),
            "defect_avg_confidence": round(avg_conf, 4),
            "defect_unique_components": float(unique_components),
            "defect_density": round(total / max(unique_components, 1), 4),
            "has_critical_defects": 1.0 if critical > 0 else 0.0,
        }

    def _health_features(self, inp: PredictionInput) -> dict[str, float]:
        hs = inp.health_score or 100.0
        cs = inp.component_scores or {}
        return {
            "health_score": hs,
            "health_score_normalized": hs / 100.0,
            "health_deficit": (100.0 - hs) / 100.0,
            "component_score_min": min(cs.values()) if cs else 100.0,
            "component_score_max": max(cs.values()) if cs else 100.0,
            "component_score_avg": sum(cs.values()) / max(len(cs), 1) if cs else 100.0,
            "component_score_std": self._std(cs.values()) if cs else 0.0,
        }

    def _maintenance_features(self, inp: PredictionInput) -> dict[str, float]:
        return {
            "days_since_last_inspection": float(inp.days_since_last_inspection),
            "days_since_last_maintenance": float(inp.days_since_last_maintenance),
            "overdue_maintenance_count": float(inp.overdue_maintenance_count),
            "inspection_recency_score": max(0.0, 1.0 - inp.days_since_last_inspection / 365.0),
            "maintenance_recency_score": max(0.0, 1.0 - inp.days_since_last_maintenance / 365.0),
            "maintenance_overdue_flag": 1.0 if inp.overdue_maintenance_count > 0 else 0.0,
        }

    def _weather_features(self, inp: PredictionInput) -> dict[str, float]:
        wdf = inp.weather_deterioration_factor or 0.0
        return {
            "weather_deterioration": wdf,
            "weather_risk_flag": 1.0 if wdf > 0.3 else 0.0,
        }

    def _tower_features(self, inp: PredictionInput) -> dict[str, float]:
        return {
            "tower_age_years": inp.tower_age_years,
            "tower_age_days": inp.tower_age_years * 365.0,
        }

    def _interaction_features(self, inp: PredictionInput) -> dict[str, float]:
        hs = inp.health_score or 100.0
        defect_count = len(inp.defects)
        return {
            "health_defect_interaction": (100.0 - hs) / 100.0 * min(defect_count, 10) / 10.0,
            "age_defect_interaction": inp.tower_age_years * min(defect_count, 10) / 100.0,
            "maintenance_health_interaction": (100.0 - hs) / 100.0 * min(inp.overdue_maintenance_count, 5) / 5.0,
        }

    FEATURE_NAMES: list[str] = [
        "defect_total", "defect_critical", "defect_high", "defect_medium", "defect_low",
        "defect_severity_score", "defect_avg_confidence", "defect_unique_components",
        "defect_density", "has_critical_defects",
        "health_score", "health_score_normalized", "health_deficit",
        "component_score_min", "component_score_max", "component_score_avg", "component_score_std",
        "days_since_last_inspection", "days_since_last_maintenance",
        "overdue_maintenance_count", "inspection_recency_score",
        "maintenance_recency_score", "maintenance_overdue_flag",
        "weather_deterioration", "weather_risk_flag",
        "tower_age_years", "tower_age_days",
        "health_defect_interaction", "age_defect_interaction", "maintenance_health_interaction",
    ]

    @staticmethod
    def _std(values) -> float:
        if not values:
            return 0.0
        n = len(values)
        mean = sum(values) / n
        variance = sum((v - mean) ** 2 for v in values) / n
        return variance ** 0.5
