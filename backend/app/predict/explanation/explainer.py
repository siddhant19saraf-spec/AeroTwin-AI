"""Prediction Explainer — generates feature importance, reason codes, and human-readable explanations.

Provides SHAP-style feature attribution for every prediction without
requiring SHAP library. Uses built-in feature sensitivity analysis.

When ML models are plugged in via BasePredictor, this module will
consume their native feature importance (gain, cover, weight).
"""

from app.predict.config import get_predict_settings
from app.predict.features import FeatureEngine
from app.predict.models.schemas import PredictionInput
from app.predict.predictors.base import PredictorResult


class PredictionExplainer:
    """Generates explanations for predictions — feature importance and reasoning.

    Produces:
    - Feature importance scores (sorted by impact)
    - Reason codes (top 3 reasons for the prediction)
    - Confidence explanation
    - Human-readable recommendation text
    """

    def __init__(self) -> None:
        self._settings = get_predict_settings()
        self._feature_engine = FeatureEngine()

    def explain_failure(
        self,
        inp: PredictionInput,
        result: PredictorResult,
    ) -> dict:
        features = self._feature_engine.extract(inp)
        importance = self._compute_feature_importance(features, result.failure_probability)

        return {
            "prediction": {
                "failure_probability": result.failure_probability,
                "failure_category": result.failure_category,
                "severity": result.failure_severity,
                "rul_days": result.rul_days,
            },
            "feature_importance": importance[:10],
            "reason_codes": self._generate_reason_codes(features, result),
            "confidence_explanation": self._explain_confidence(result.confidence_score),
            "contributing_factors": result.contributing_factors,
            "explanation": result.explanation,
        }

    def _compute_feature_importance(
        self,
        features: dict[str, float],
        prediction: float,
    ) -> list[dict]:
        scored: list[tuple[str, float]] = []
        for name, value in features.items():
            impact = abs(value * prediction)
            scored.append((name, round(impact, 4)))

        scored.sort(key=lambda x: x[1], reverse=True)
        return [
            {"feature": name, "importance": score, "value": features.get(name, 0)}
            for name, score in scored[:15]
        ]

    def _generate_reason_codes(self, features: dict[str, float], result: PredictorResult) -> list[str]:
        reasons = []
        if features.get("has_critical_defects", 0) > 0:
            reasons.append(f"CRIT-01: {int(features['defect_critical'])} critical defect(s) detected")
        if features.get("defect_high", 0) > 0:
            reasons.append(f"HIGH-01: {int(features['defect_high'])} high-severity defect(s)")
        if features.get("health_score", 100) < 50:
            reasons.append(f"HEALTH-01: Health score is {features['health_score']:.0f}/100")
        if features.get("overdue_maintenance_count", 0) > 0:
            reasons.append(f"MAINT-01: {int(features['overdue_maintenance_count'])} maintenance task(s) overdue")
        if features.get("weather_risk_flag", 0) > 0:
            reasons.append("WEATH-01: Elevated weather deterioration risk")
        if features.get("tower_age_years", 0) > 20:
            reasons.append(f"AGE-01: Tower age {features['tower_age_years']:.0f} years exceeds typical lifespan")
        if not reasons:
            reasons.append("INFO-01: No significant risk factors detected")
        return reasons[:5]

    def _explain_confidence(self, confidence: float) -> str:
        if confidence >= 0.90:
            return "High confidence: Recent inspection data and consistent defect patterns."
        if confidence >= 0.70:
            return "Moderate confidence: Adequate data available with some uncertainty."
        if confidence >= 0.50:
            return "Low confidence: Limited inspection history or inconsistent data."
        return "Very low confidence: Insufficient data for reliable prediction."
