"""PredictEngine — top-level orchestrator for all predictive maintenance operations.

Provides a unified facade over all sub-engines (failure, RUL, recommendation,
impact, forecasts, explanation). Accepts a PredictionInput and returns
a ComponentPrediction with all results.

Usage:
    engine = PredictEngine()
    result = await engine.predict_all(inp, component="antenna")
"""

from dataclasses import dataclass, field
from uuid import UUID

from app.predict.config import get_predict_settings
from app.predict.explanation.explainer import PredictionExplainer
from app.predict.failure.engine import FailurePredictionEngine
from app.predict.forecast.health import HealthForecaster
from app.predict.forecast.risk import RiskForecaster
from app.predict.impact.analyzer import ImpactAnalyzer
from app.predict.models.schemas import (
    BusinessImpact,
    ComponentPrediction,
    FailurePrediction,
    FleetPredictionResult,
    HealthForecast,
    MaintenanceRecommendation,
    PredictionInput,
    RiskForecast,
    RULPrediction,
)
from app.predict.predictors.factory import PredictorFactory
from app.predict.recommendation.engine import RecommendationEngine
from app.predict.rul.estimator import RULEstimator


@dataclass
class PredictEngineResult:
    component: str
    failure: FailurePrediction | None = None
    rul: RULPrediction | None = None
    recommendation: MaintenanceRecommendation | None = None
    impact: BusinessImpact | None = None
    risk_forecasts: list[RiskForecast] = field(default_factory=list)
    health_forecasts: list[HealthForecast] = field(default_factory=list)
    explanation: dict | None = None


class PredictEngine:
    """Unified facade over all prediction sub-engines.

    Inject dependencies for testability:
        engine = PredictEngine(failure_engine=..., rul_estimator=...)
    """

    def __init__(
        self,
        failure_engine: FailurePredictionEngine | None = None,
        rul_estimator: RULEstimator | None = None,
        recommendation_engine: RecommendationEngine | None = None,
        impact_analyzer: ImpactAnalyzer | None = None,
        risk_forecaster: RiskForecaster | None = None,
        health_forecaster: HealthForecaster | None = None,
        explainer: PredictionExplainer | None = None,
    ) -> None:
        self._settings = get_predict_settings()
        self._failure = failure_engine or FailurePredictionEngine()
        self._rul = rul_estimator or RULEstimator()
        self._recommendation = recommendation_engine or RecommendationEngine()
        self._impact = impact_analyzer or ImpactAnalyzer()
        self._risk_forecast = risk_forecaster or RiskForecaster()
        self._health_forecast = health_forecaster or HealthForecaster()
        self._explainer = explainer or PredictionExplainer()

    async def predict_component(
        self, inp: PredictionInput, component: str
    ) -> PredictEngineResult:
        """Run all predictions for a single component."""
        failure = await self._failure.predict(inp, component)
        rul = await self._rul.estimate(inp, component)
        recommendation = await self._recommendation.recommend(
            inp, component,
            failure_probability=failure.probability,
            severity=failure.failure_severity.value,
            rul_days=rul.rul_days,
            wear_level=rul.wear_level,
        )
        impact = await self._impact.analyze(
            inp, component,
            failure_probability=failure.probability,
            severity=failure.failure_severity.value,
            rul_days=rul.rul_days,
            priority=recommendation.priority,
            estimated_duration_hours=recommendation.estimated_duration_hours or 1.0,
        )
        risk_fc = await self._risk_forecast.forecast(inp)
        health_fc = await self._health_forecast.forecast(inp)

        return PredictEngineResult(
            component=component,
            failure=failure,
            rul=rul,
            recommendation=recommendation,
            impact=impact,
            risk_forecasts=risk_fc,
            health_forecasts=health_fc,
        )

    async def predict_asset(
        self, inp: PredictionInput, components: list[str] | None = None
    ) -> ComponentPrediction:
        """Run predictions for all provided (or all known) components of an asset."""
        targets = components or ["tower_structure", "antenna", "cable", "insulator", "fastener", "foundation", "lighting"]

        results = [await self.predict_component(inp, comp) for comp in targets]

        return ComponentPrediction(
            component=inp.tower_id.hex[:8],
            failure=results[0].failure if results else None,
            rul=results[0].rul if results else None,
            recommendation=results[0].recommendation if results else None,
            impact=results[0].impact if results else None,
            risk_forecasts=results[0].risk_forecasts if results else [],
            health_forecasts=results[0].health_forecasts if results else [],
        )

    async def predict_fleet(
        self, inputs: list[PredictionInput]
    ) -> FleetPredictionResult:
        """Run predictions across multiple towers (fleet-wide)."""
        tower_ids: set[UUID] = {inp.tower_id for inp in inputs}
        predictions: list[ComponentPrediction] = []

        for inp in inputs:
            pred = await self.predict_asset(inp)
            predictions.append(pred)

        risk_scores = [
            p.impact.total_estimated_cost if p.impact else 0 for p in predictions
        ]
        avg_risk = sum(risk_scores) / max(len(risk_scores), 1)
        avg_health = sum(
            inp.health_score or 0 for inp in inputs
        ) / max(len(inputs), 1)

        return FleetPredictionResult(
            tower_id=list(tower_ids)[0] if tower_ids else UUID(int=0),
            predictions=predictions,
            overall_fleet_risk_score=min(100.0, avg_risk / 1000),
            overall_fleet_health_score=avg_health,
            critical_count=sum(
                1 for p in predictions if p.failure and p.failure.failure_severity.value == "critical"
            ),
            urgent_count=sum(
                1 for p in predictions if p.failure and p.failure.failure_severity.value == "high"
            ),
            total_estimated_repair_cost=sum(
                p.impact.estimated_repair_cost if p.impact else 0 for p in predictions
            ),
            total_estimated_downtime_hours=sum(
                p.impact.estimated_downtime_hours if p.impact else 0 for p in predictions
            ),
        )

    async def get_explanation(
        self, inp: PredictionInput, component: str
    ) -> dict | None:
        """Generate SHAP-style explanation for a component prediction."""
        predictor = PredictorFactory.create()
        result = await predictor.predict(inp)
        return self._explainer.explain_failure(inp, result)
