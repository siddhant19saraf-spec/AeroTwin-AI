"""Comprehensive tests for the Predictive Maintenance Intelligence Engine."""

from datetime import date
from uuid import UUID

import pytest

from app.predict.config import get_predict_settings
from app.predict.engine import PredictEngine
from app.predict.explanation.explainer import PredictionExplainer
from app.predict.failure.engine import FailurePredictionEngine
from app.predict.features import FeatureEngine
from app.predict.forecast.health import HealthForecaster
from app.predict.forecast.risk import RiskForecaster
from app.predict.impact.analyzer import ImpactAnalyzer
from app.predict.models.enums import (
    ComponentWearLevel,
    FailureCategory,
    FailureSeverity,
    ForecastInterval,
    MaintenancePriority,
)
from app.predict.models.schemas import PredictionInput
from app.predict.predictors.base import (
    PREDICTOR_REGISTRY,
    BasePredictor,
    PredictorMetadata,
    PredictorResult,
    register_predictor,
)
from app.predict.predictors.catboost_predictor import CatBoostPredictor
from app.predict.predictors.factory import PredictorFactory
from app.predict.predictors.hybrid_predictor import HybridPredictor
from app.predict.predictors.lightgbm_predictor import LightGBMPredictor
from app.predict.predictors.lstm_predictor import LSTMPredictor
from app.predict.predictors.random_forest_predictor import RandomForestPredictor
from app.predict.predictors.statistical import StatisticalPredictor
from app.predict.predictors.time_series_predictor import TimeSeriesPredictor
from app.predict.predictors.transformer_predictor import TransformerPredictor
from app.predict.predictors.xgboost_predictor import XGBoostPredictor
from app.predict.recommendation.engine import RecommendationEngine
from app.predict.rul.estimator import RULEstimator

# ── Fixtures ──────────────────────────────────────────────────────────────

@pytest.fixture
def sample_input() -> PredictionInput:
    return PredictionInput(
        tower_id=UUID("12345678-1234-5678-1234-567812345678"),
        defects=[
            {"component": "antenna", "severity": "critical", "confidence_score": 0.92},
            {"component": "cable", "severity": "high", "confidence_score": 0.78},
        ],
        health_score=55.0,
        component_scores={"structural": 60.0, "electrical": 50.0, "mechanical": 70.0},
        days_since_last_inspection=90,
        days_since_last_maintenance=120,
        overdue_maintenance_count=2,
        weather_deterioration_factor=0.4,
        tower_age_years=12.5,
        tower_type="lattice",
        region="us-east",
    )


@pytest.fixture
def healthy_input() -> PredictionInput:
    return PredictionInput(
        tower_id=UUID("87654321-8765-4321-8765-432187654321"),
        defects=[],
        health_score=95.0,
        component_scores={"structural": 95.0, "electrical": 94.0, "mechanical": 96.0},
        days_since_last_inspection=15,
        days_since_last_maintenance=30,
        overdue_maintenance_count=0,
        weather_deterioration_factor=0.05,
        tower_age_years=3.0,
        tower_type="monopole",
        region="us-west",
    )


@pytest.fixture
def engine() -> PredictEngine:
    return PredictEngine()


# ── Test PredictionInput ─────────────────────────────────────────────────

class TestPredictionInput:
    def test_defaults(self):
        inp = PredictionInput(tower_id=UUID(int=0))
        assert inp.defects == []
        assert inp.health_score is None
        assert inp.days_since_last_inspection == 0
        assert inp.overdue_maintenance_count == 0

    def test_with_defects(self, sample_input: PredictionInput):
        assert len(sample_input.defects) == 2
        assert sample_input.health_score == 55.0
        assert sample_input.tower_age_years == 12.5

    def test_healthy_asset(self, healthy_input: PredictionInput):
        assert healthy_input.defects == []
        assert healthy_input.health_score == 95.0


# ── Test FeatureEngine ───────────────────────────────────────────────────

class TestFeatureEngine:
    def test_extract(self, sample_input: PredictionInput):
        fe = FeatureEngine()
        features = fe.extract(sample_input)
        assert isinstance(features, dict)
        assert features["defect_total"] == 2.0
        assert features["defect_critical"] == 1.0
        assert features["defect_high"] == 1.0
        assert features["has_critical_defects"] == 1.0
        assert features["health_score"] == 55.0
        assert features["tower_age_years"] == 12.5
        assert features["weather_risk_flag"] == 1.0

    def test_extract_healthy(self, healthy_input: PredictionInput):
        fe = FeatureEngine()
        features = fe.extract(healthy_input)
        assert features["defect_total"] == 0.0
        assert features["has_critical_defects"] == 0.0
        assert features["weather_risk_flag"] == 0.0
        assert features["health_score_normalized"] == 0.95

    def test_extract_batch(self, sample_input: PredictionInput, healthy_input: PredictionInput):
        fe = FeatureEngine()
        batch = fe.extract_batch([sample_input, healthy_input])
        assert len(batch) == 2
        assert batch[0]["defect_total"] == 2.0
        assert batch[1]["defect_total"] == 0.0

    def test_feature_names(self):
        fe = FeatureEngine()
        assert len(fe.FEATURE_NAMES) == 30
        assert "defect_total" in fe.FEATURE_NAMES
        assert "health_score" in fe.FEATURE_NAMES
        assert "weather_deterioration" in fe.FEATURE_NAMES


# ── Test Predictors ──────────────────────────────────────────────────────

class TestBasePredictor:
    def test_registry_empty(self):
        assert "test_predictor" not in PREDICTOR_REGISTRY

    def test_registry_contains_statistical(self):
        assert "statistical" in PREDICTOR_REGISTRY
        assert "default" in PREDICTOR_REGISTRY

    def test_registry_contains_ml_models(self):
        for name in ["lightgbm", "xgboost", "xgb", "catboost", "random_forest",
                      "time_series", "lstm", "transformer", "hybrid", "ensemble"]:
            assert name in PREDICTOR_REGISTRY, f"Missing predictor: {name}"


class TestStatisticalPredictor:
    @pytest.mark.asyncio
    async def test_predict_with_defects(self, sample_input: PredictionInput):
        predictor = StatisticalPredictor()
        result = await predictor.predict(sample_input)
        assert 0 <= result.failure_probability <= 1
        assert result.rul_days >= 1
        assert result.confidence_score > 0
        assert len(result.contributing_factors) > 0
        assert result.explanation is not None
        assert result.raw_scores is not None

    @pytest.mark.asyncio
    async def test_predict_healthy(self, healthy_input: PredictionInput):
        predictor = StatisticalPredictor()
        result = await predictor.predict(healthy_input)
        assert result.failure_probability == 0.0
        assert result.rul_days == 365
        assert result.wear_level == ComponentWearLevel.new.value
        assert "No defects detected" in (result.explanation or "")

    @pytest.mark.asyncio
    async def test_predict_batch(self, sample_input: PredictionInput, healthy_input: PredictionInput):
        predictor = StatisticalPredictor()
        results = await predictor.predict_batch([sample_input, healthy_input])
        assert len(results) == 2
        assert results[0].failure_probability > 0
        assert results[1].failure_probability == 0

    @pytest.mark.asyncio
    async def test_metadata(self):
        predictor = StatisticalPredictor()
        meta = predictor.metadata
        assert meta.name == "statistical"
        assert meta.model_type == "weibull+heuristic"
        assert meta.supports_explanation is True


class TestLightGBMPredictor:
    @pytest.mark.asyncio
    async def test_predict(self, sample_input: PredictionInput):
        predictor = LightGBMPredictor()
        await predictor.load()
        result = await predictor.predict(sample_input)
        assert 0 <= result.failure_probability <= 1
        meta = predictor.metadata
        assert meta.name == "lightgbm"

    @pytest.mark.asyncio
    async def test_predict_healthy(self, healthy_input: PredictionInput):
        predictor = LightGBMPredictor()
        result = await predictor.predict(healthy_input)
        assert result.failure_probability < 0.5


class TestXGBoostPredictor:
    @pytest.mark.asyncio
    async def test_predict(self, sample_input: PredictionInput):
        predictor = XGBoostPredictor()
        result = await predictor.predict(sample_input)
        assert 0 <= result.failure_probability <= 1
        assert predictor.metadata.framework == "xgboost"


class TestCatBoostPredictor:
    @pytest.mark.asyncio
    async def test_predict(self, sample_input: PredictionInput):
        predictor = CatBoostPredictor()
        result = await predictor.predict(sample_input)
        assert 0 <= result.failure_probability <= 1
        assert predictor.metadata.framework == "catboost"


class TestRandomForestPredictor:
    @pytest.mark.asyncio
    async def test_predict(self, sample_input: PredictionInput):
        predictor = RandomForestPredictor()
        result = await predictor.predict(sample_input)
        assert 0 <= result.failure_probability <= 1
        assert predictor.metadata.model_type == "ensemble"


class TestTimeSeriesPredictor:
    @pytest.mark.asyncio
    async def test_predict(self, sample_input: PredictionInput):
        predictor = TimeSeriesPredictor()
        result = await predictor.predict(sample_input)
        assert 0 <= result.failure_probability <= 1

    @pytest.mark.asyncio
    async def test_predict_healthy(self, healthy_input: PredictionInput):
        predictor = TimeSeriesPredictor()
        result = await predictor.predict(healthy_input)
        assert result.rul_days >= 300


class TestLSTMPredictor:
    @pytest.mark.asyncio
    async def test_predict(self, sample_input: PredictionInput):
        predictor = LSTMPredictor()
        result = await predictor.predict(sample_input)
        assert predictor.metadata.framework == "pytorch"


class TestTransformerPredictor:
    @pytest.mark.asyncio
    async def test_predict(self, sample_input: PredictionInput):
        predictor = TransformerPredictor()
        result = await predictor.predict(sample_input)
        assert predictor.metadata.model_type == "attention"


class TestHybridPredictor:
    @pytest.mark.asyncio
    async def test_predict(self, sample_input: PredictionInput):
        predictor = HybridPredictor()
        await predictor.load()
        result = await predictor.predict(sample_input)
        assert 0 <= result.failure_probability <= 1
        assert result.rul_days >= 1

    @pytest.mark.asyncio
    async def test_ensemble_registration(self):
        assert "hybrid" in PREDICTOR_REGISTRY
        assert "ensemble" in PREDICTOR_REGISTRY


# ── Test PredictorFactory ────────────────────────────────────────────────

class TestPredictorFactory:
    def test_create_default(self):
        predictor = PredictorFactory.create()
        assert isinstance(predictor, BasePredictor)

    def test_create_by_name(self):
        for name in ["statistical", "lightgbm", "xgboost", "catboost",
                       "random_forest", "time_series", "hybrid"]:
            predictor = PredictorFactory.create(name)
            assert isinstance(predictor, BasePredictor)
            assert predictor.metadata.name == name

    def test_create_unknown_raises(self):
        with pytest.raises(ValueError, match="Unknown predictor"):
            PredictorFactory.create("nonexistent_predictor")

    def test_list_available(self):
        available = PredictorFactory.list_available()
        assert "statistical" in available
        assert "lightgbm" in available
        assert "xgboost" in available
        assert len(available) >= 10


# ── Test FailurePredictionEngine ─────────────────────────────────────────

class TestFailurePredictionEngine:
    @pytest.mark.asyncio
    async def test_predict(self, sample_input: PredictionInput):
        engine = FailurePredictionEngine()
        result = await engine.predict(sample_input, "antenna")
        assert result.component == "antenna"
        assert 0 <= result.probability <= 1
        assert result.failure_category in FailureCategory
        assert result.failure_severity in FailureSeverity
        assert result.expected_failure_window_start is not None
        assert result.expected_failure_window_end is not None
        assert result.confidence_score > 0
        assert len(result.contributing_factors) > 0

    @pytest.mark.asyncio
    async def test_predict_batch(self, sample_input: PredictionInput):
        engine = FailurePredictionEngine()
        results = await engine.predict_batch([(sample_input, "antenna"), (sample_input, "cable")])
        assert len(results) == 2
        assert results[0].component == "antenna"
        assert results[1].component == "cable"

    @pytest.mark.asyncio
    async def test_failure_window_logic(self, sample_input: PredictionInput):
        engine = FailurePredictionEngine()
        result = await engine.predict(sample_input, "antenna")
        today = date.today()
        assert result.expected_failure_window_start >= today
        assert result.expected_failure_window_end > result.expected_failure_window_start


# ── Test RULEstimator ────────────────────────────────────────────────────

class TestRULEstimator:
    @pytest.mark.asyncio
    async def test_estimate(self, sample_input: PredictionInput):
        estimator = RULEstimator()
        result = await estimator.estimate(sample_input, "antenna")
        assert result.component == "antenna"
        assert result.rul_days >= 0
        assert result.wear_level in [w.value for w in ComponentWearLevel]
        assert result.health_trend in ("improving", "stable", "declining")
        assert result.expected_replacement_date is not None
        assert result.confidence_score > 0

    @pytest.mark.asyncio
    async def test_estimate_healthy(self, healthy_input: PredictionInput):
        estimator = RULEstimator()
        result = await estimator.estimate(healthy_input, "tower_structure")
        assert result.rul_days >= 300
        assert result.wear_level == ComponentWearLevel.new.value

    @pytest.mark.asyncio
    async def test_health_trend(self, sample_input: PredictionInput):
        estimator = RULEstimator()
        result = await estimator.estimate(sample_input, "antenna")
        assert result.health_trend in ("improving", "stable", "declining")


# ── Test RecommendationEngine ────────────────────────────────────────────

class TestRecommendationEngine:
    @pytest.mark.asyncio
    async def test_recommend_critical(self, sample_input: PredictionInput):
        engine = RecommendationEngine()
        result = await engine.recommend(
            sample_input, "antenna",
            failure_probability=0.85, severity="critical", rul_days=5, wear_level="end_of_life",
        )
        assert result.priority == MaintenancePriority.immediate
        assert "immediate" in result.recommendation.lower() or "emergency" in result.recommendation.lower()
        assert len(result.required_skills) > 0

    @pytest.mark.asyncio
    async def test_recommend_healthy(self, healthy_input: PredictionInput):
        engine = RecommendationEngine()
        result = await engine.recommend(
            healthy_input, "tower_structure",
            failure_probability=0.01, severity="low", rul_days=365, wear_level="new",
        )
        assert result.priority in (MaintenancePriority.planned, MaintenancePriority.monitor)
        assert result.estimated_duration_hours is not None

    @pytest.mark.asyncio
    async def test_recommendation_resources(self, sample_input: PredictionInput):
        engine = RecommendationEngine()
        immediate = await engine.recommend(
            sample_input, "antenna", failure_probability=0.9, severity="critical", rul_days=5, wear_level="end_of_life",
        )
        assert len(immediate.required_skills) >= 2
        assert len(immediate.replacement_parts) >= 1


# ── Test ImpactAnalyzer ──────────────────────────────────────────────────

class TestImpactAnalyzer:
    @pytest.mark.asyncio
    async def test_analyze_critical(self, sample_input: PredictionInput):
        analyzer = ImpactAnalyzer()
        result = await analyzer.analyze(
            sample_input, "antenna",
            failure_probability=0.85, severity="critical", rul_days=5,
            priority=MaintenancePriority.immediate, estimated_duration_hours=8.0,
        )
        assert result.total_estimated_cost > 0
        assert result.estimated_downtime_hours >= 24
        assert result.priority_score >= 50

    @pytest.mark.asyncio
    async def test_analyze_low_impact(self, healthy_input: PredictionInput):
        analyzer = ImpactAnalyzer()
        result = await analyzer.analyze(
            healthy_input, "tower_structure",
            failure_probability=0.01, severity="low", rul_days=365,
            priority=MaintenancePriority.monitor, estimated_duration_hours=1.0,
        )
        assert result.total_estimated_cost > 0
        assert result.priority_score < 50

    @pytest.mark.asyncio
    async def test_cost_breakdown(self, sample_input: PredictionInput):
        analyzer = ImpactAnalyzer()
        result = await analyzer.analyze(
            sample_input, "antenna",
            failure_probability=0.85, severity="critical", rul_days=5,
            priority=MaintenancePriority.immediate, estimated_duration_hours=8.0,
        )
        assert result.estimated_repair_cost > 0
        assert result.estimated_downtime_cost > 0
        assert result.estimated_risk_cost > 0
        assert result.total_estimated_cost == pytest.approx(
            result.estimated_repair_cost + result.estimated_downtime_cost + result.estimated_risk_cost
        )


# ── Test RiskForecaster ──────────────────────────────────────────────────

class TestRiskForecaster:
    @pytest.mark.asyncio
    async def test_forecast(self, sample_input: PredictionInput):
        forecaster = RiskForecaster()
        results = await forecaster.forecast(sample_input)
        assert len(results) == 4
        for r in results:
            assert 0 <= r.predicted_risk_score <= 100
            assert r.interval in ForecastInterval
            assert r.confidence_score > 0

    @pytest.mark.asyncio
    async def test_forecast_increasing_risk(self, sample_input: PredictionInput):
        forecaster = RiskForecaster()
        results = await forecaster.forecast(sample_input)
        scores = [r.predicted_risk_score for r in results]
        assert scores[3] >= scores[0]

    @pytest.mark.asyncio
    async def test_forecast_healthy(self, healthy_input: PredictionInput):
        forecaster = RiskForecaster()
        results = await forecaster.forecast(healthy_input)
        for r in results:
            assert r.predicted_risk_score < 30


# ── Test HealthForecaster ────────────────────────────────────────────────

class TestHealthForecaster:
    @pytest.mark.asyncio
    async def test_forecast(self, sample_input: PredictionInput):
        forecaster = HealthForecaster()
        results = await forecaster.forecast(sample_input)
        assert len(results) == 4
        for r in results:
            assert 0 <= r.predicted_health_score <= 100
            assert r.interval in ForecastInterval
            assert r.confidence_score > 0

    @pytest.mark.asyncio
    async def test_forecast_declining_health(self, sample_input: PredictionInput):
        forecaster = HealthForecaster()
        results = await forecaster.forecast(sample_input)
        scores = [r.predicted_health_score for r in results]
        assert scores[0] >= scores[-1]

    @pytest.mark.asyncio
    async def test_forecast_healthy_stable(self, healthy_input: PredictionInput):
        forecaster = HealthForecaster()
        results = await forecaster.forecast(healthy_input)
        for r in results:
            assert r.predicted_health_score >= 80


# ── Test PredictionExplainer ─────────────────────────────────────────────

class TestPredictionExplainer:
    @pytest.mark.asyncio
    async def test_explain_failure(self, sample_input: PredictionInput):
        predictor = StatisticalPredictor()
        result = await predictor.predict(sample_input)
        explainer = PredictionExplainer()
        explanation = explainer.explain_failure(sample_input, result)
        assert "prediction" in explanation
        assert "feature_importance" in explanation
        assert "reason_codes" in explanation
        assert "confidence_explanation" in explanation
        assert "contributing_factors" in explanation

    @pytest.mark.asyncio
    async def test_feature_importance(self, sample_input: PredictionInput):
        predictor = StatisticalPredictor()
        result = await predictor.predict(sample_input)
        explainer = PredictionExplainer()
        explanation = explainer.explain_failure(sample_input, result)
        assert len(explanation["feature_importance"]) <= 15
        if len(explanation["feature_importance"]) > 0:
            first = explanation["feature_importance"][0]
            assert "feature" in first
            assert "importance" in first
            assert "value" in first

    @pytest.mark.asyncio
    async def test_reason_codes(self, sample_input: PredictionInput):
        predictor = StatisticalPredictor()
        result = await predictor.predict(sample_input)
        explainer = PredictionExplainer()
        explanation = explainer.explain_failure(sample_input, result)
        codes = explanation["reason_codes"]
        assert len(codes) > 0
        assert any("CRIT" in c for c in codes)

    def test_confidence_explanation(self):
        explainer = PredictionExplainer()
        high = explainer._explain_confidence(0.95)
        assert "High confidence" in high
        low = explainer._explain_confidence(0.40)
        assert "Low confidence" in low or "Very low" in low


# ── Test PredictEngine ───────────────────────────────────────────────────

class TestPredictEngine:
    @pytest.mark.asyncio
    async def test_predict_component(self, sample_input: PredictionInput, engine: PredictEngine):
        result = await engine.predict_component(sample_input, "antenna")
        assert result.component == "antenna"
        assert result.failure is not None
        assert result.rul is not None
        assert result.recommendation is not None
        assert result.impact is not None
        assert len(result.risk_forecasts) == 4
        assert len(result.health_forecasts) == 4

    @pytest.mark.asyncio
    async def test_predict_asset(self, sample_input: PredictionInput, engine: PredictEngine):
        result = await engine.predict_asset(sample_input)
        assert result.component is not None
        assert result.failure is not None

    @pytest.mark.asyncio
    async def test_predict_fleet(self, sample_input: PredictionInput, healthy_input: PredictionInput, engine: PredictEngine):
        result = await engine.predict_fleet([sample_input, healthy_input])
        assert result.overall_fleet_health_score is not None
        assert result.overall_fleet_risk_score is not None
        assert result.total_estimated_repair_cost >= 0

    @pytest.mark.asyncio
    async def test_explain(self, sample_input: PredictionInput, engine: PredictEngine):
        explanation = await engine.get_explanation(sample_input, "antenna")
        assert explanation is not None
        assert "feature_importance" in explanation

    @pytest.mark.asyncio
    async def test_dependency_injection(self, sample_input: PredictionInput):
        custom_failure = FailurePredictionEngine()
        custom_rul = RULEstimator()
        custom_rec = RecommendationEngine()
        custom_impact = ImpactAnalyzer()
        custom_risk = RiskForecaster()
        custom_health = HealthForecaster()
        custom_explain = PredictionExplainer()

        engine = PredictEngine(
            failure_engine=custom_failure,
            rul_estimator=custom_rul,
            recommendation_engine=custom_rec,
            impact_analyzer=custom_impact,
            risk_forecaster=custom_risk,
            health_forecaster=custom_health,
            explainer=custom_explain,
        )
        result = await engine.predict_component(sample_input, "antenna")
        assert result.failure is not None


# ── Test PredictSettings ────────────────────────────────────────────────

class TestPredictSettings:
    def test_failure_thresholds(self):
        settings = get_predict_settings()
        thresholds = settings.failure_thresholds
        assert "critical" in thresholds
        assert "high" in thresholds
        assert "medium" in thresholds
        assert thresholds["critical"] > thresholds["high"] > thresholds["medium"]

    def test_forecast_intervals(self):
        settings = get_predict_settings()
        intervals = settings.forecast_intervals
        assert 7 in intervals
        assert 30 in intervals
        assert 90 in intervals
        assert 365 in intervals

    def test_rul_days(self):
        settings = get_predict_settings()
        assert settings.rul_critical_days <= settings.rul_high_days <= settings.rul_medium_days


# ── Test Failover and Edge Cases ─────────────────────────────────────────

class TestEdgeCases:
    @pytest.mark.asyncio
    async def test_empty_defects(self):
        inp = PredictionInput(tower_id=UUID(int=0), defects=[])
        engine = PredictEngine()
        result = await engine.predict_component(inp, "tower_structure")
        assert result.failure is not None
        assert result.rul is not None

    @pytest.mark.asyncio
    async def test_max_defects(self):
        inp = PredictionInput(
            tower_id=UUID(int=0),
            defects=[{"severity": "critical", "confidence_score": 1.0}] * 100,
            health_score=5.0,
        )
        engine = PredictEngine()
        result = await engine.predict_component(inp, "tower_structure")
        assert result.failure is not None
        assert result.failure.probability > 0.5

    @pytest.mark.asyncio
    async def test_null_health_score(self):
        inp = PredictionInput(
            tower_id=UUID(int=0),
            defects=[{"severity": "medium", "confidence_score": 0.7}],
            health_score=None,
        )
        engine = PredictEngine()
        result = await engine.predict_component(inp, "antenna")
        assert result.failure is not None

    @pytest.mark.asyncio
    async def test_all_predictors_produce_consistent_output(self, sample_input: PredictionInput):
        results = []
        for name in ["statistical", "lightgbm", "xgboost", "time_series", "hybrid"]:
            predictor = PredictorFactory.create(name)
            if name in ("hybrid",):
                await predictor.load()
            result = await predictor.predict(sample_input)
            results.append(result)
        # All should produce failure probability in valid range
        for r in results:
            assert 0 <= r.failure_probability <= 1
            assert r.rul_days >= 1
            assert 0 <= r.confidence_score <= 1


class TestCustomPredictor:
    """Additional factory tests for edge cases."""

    def test_register_custom_predictor(self):
        @register_predictor("test_custom")
        class CustomPredictor(BasePredictor):
            async def load(self): pass
            async def predict(self, inp): return PredictorResult()
            async def predict_batch(self, inputs): return [PredictorResult()]
            @property
            def metadata(self): return PredictorMetadata(name="test", version="1", model_type="test", framework="test")

        assert "test_custom" in PREDICTOR_REGISTRY
        predictor = PredictorFactory.create("test_custom")
        assert isinstance(predictor, CustomPredictor)
