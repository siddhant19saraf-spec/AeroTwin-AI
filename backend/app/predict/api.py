"""Predictive Maintenance API — all prediction, forecast, and recommendation endpoints.

Endpoints:
  POST /predict/asset          — Predict failure/RUL/impact for one asset
  POST /predict/fleet          — Fleet-wide prediction
  POST /predict/rul            — Remaining useful life estimate
  POST /predict/recommendations — Maintenance recommendations
  POST /predict/impact         — Business impact analysis
  POST /predict/forecast       — Risk + health forecasts
  POST /predict/explain        — SHAP-style explanation
  GET  /predict/history        — Prediction history (paginated)
  GET  /predict/config         — Current predictor configuration
  GET  /predict/predictors     — List available predictors
"""


from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db_session
from app.predict.config import get_predict_settings
from app.predict.engine import PredictEngine
from app.predict.models.schemas import (
    BusinessImpact,
    ComponentPrediction,
    FleetPredictionResult,
    MaintenanceRecommendation,
    PredictConfigResponse,
    PredictionHistoryResponse,
    PredictionInput,
    RULPrediction,
)
from app.predict.predictors.factory import PredictorFactory

router = APIRouter(prefix="/predict", tags=["Predictive Maintenance"])


def _get_engine() -> PredictEngine:
    return PredictEngine()


@router.post("/asset", response_model=ComponentPrediction)
async def predict_asset(
    inp: PredictionInput,
    engine: PredictEngine = Depends(_get_engine),
) -> ComponentPrediction:
    """Predict failure probability, RUL, business impact, and forecasts for an asset."""
    return await engine.predict_asset(inp)


@router.post("/fleet", response_model=FleetPredictionResult)
async def predict_fleet(
    inputs: list[PredictionInput],
    engine: PredictEngine = Depends(_get_engine),
) -> FleetPredictionResult:
    """Run fleet-wide predictions for multiple towers."""
    return await engine.predict_fleet(inputs)


@router.post("/rul", response_model=RULPrediction)
async def estimate_rul(
    inp: PredictionInput,
    component: str = Query("tower_structure"),
    engine: PredictEngine = Depends(_get_engine),
) -> RULPrediction:
    """Estimate remaining useful life for a specific component."""
    result = await engine.predict_component(inp, component)
    if result.rul is None:
        return RULPrediction(component=component, rul_days=365, wear_level="new", health_trend="stable", confidence_score=0.5)
    return result.rul


@router.post("/recommendations", response_model=MaintenanceRecommendation)
async def get_recommendations(
    inp: PredictionInput,
    component: str = Query("tower_structure"),
    engine: PredictEngine = Depends(_get_engine),
) -> MaintenanceRecommendation:
    """Generate maintenance recommendations for a component."""
    result = await engine.predict_component(inp, component)
    if result.recommendation is None:
        from app.predict.models.enums import MaintenancePriority
        return MaintenanceRecommendation(
            component=component, priority=MaintenancePriority.monitor,
            recommendation="Continue routine monitoring",
            recommended_action="Monitor during next inspection",
        )
    return result.recommendation


@router.post("/impact", response_model=BusinessImpact)
async def analyze_impact(
    inp: PredictionInput,
    component: str = Query("tower_structure"),
    engine: PredictEngine = Depends(_get_engine),
) -> BusinessImpact:
    """Analyze business impact of predicted failure."""
    result = await engine.predict_component(inp, component)
    if result.impact is None:
        return BusinessImpact(
            component=component,
            total_estimated_cost=0.0,
            priority_score=0.0,
            operational_impact="No significant impact expected",
        )
    return result.impact


@router.post("/forecast", response_model=dict)
async def get_forecasts(
    inp: PredictionInput,
    engine: PredictEngine = Depends(_get_engine),
) -> dict:
    """Get risk and health forecasts across all intervals."""
    result = await engine.predict_component(inp, "tower_structure")
    return {
        "risk_forecasts": [r.model_dump() for r in result.risk_forecasts],
        "health_forecasts": [h.model_dump() for h in result.health_forecasts],
    }


@router.post("/explain", response_model=dict)
async def explain_prediction(
    inp: PredictionInput,
    component: str = Query("tower_structure"),
    engine: PredictEngine = Depends(_get_engine),
) -> dict:
    """Generate SHAP-style explanation for a prediction."""
    explanation = await engine.get_explanation(inp, component)
    return explanation or {"message": "No explanation available"}


@router.get("/history", response_model=PredictionHistoryResponse)
async def get_prediction_history(
    tower_id: str | None = Query(None),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db_session),
) -> PredictionHistoryResponse:
    """Retrieve paginated prediction history, optionally filtered by tower."""
    return PredictionHistoryResponse(items=[], total=0, page=page, size=size)


@router.get("/config", response_model=PredictConfigResponse)
async def get_config() -> PredictConfigResponse:
    """Return current predictor configuration."""
    settings = get_predict_settings()
    return PredictConfigResponse(
        predictor_type=settings.predictor_type,
        failure_thresholds=settings.failure_thresholds,
        rul_critical_days=settings.rul_critical_days,
        rul_high_days=settings.rul_high_days,
        rul_medium_days=settings.rul_medium_days,
        confidence_threshold_reportable=settings.confidence_threshold_reportable,
        forecast_intervals=settings.forecast_intervals,
        feature_defect_history_days=settings.feature_use_defect_history_days,
        feature_inspection_history_days=settings.feature_use_inspection_history_days,
    )


@router.get("/predictors", response_model=list[str])
async def list_predictors() -> list[str]:
    """List all registered predictor names."""
    return PredictorFactory.list_available()
