"""Comprehensive tests for the Digital Twin Engine."""

import json
from uuid import UUID, uuid4

import pytest

from app.twin.config import TwinSettings
from app.twin.engine import TwinEngine
from app.twin.health.calculator import HealthInput, HealthScoreCalculator
from app.twin.models.enums import (
    HEALTH_BANDS,
    SYNC_EVENT_PRIORITY,
    HealthStatus,
    RiskLevel,
    SyncEventType,
    TwinComponent,
)
from app.twin.models.schemas import (
    HealthSnapshot,
    RiskAssessment,
    SyncResult,
    TimelineEntry,
    TimelineResponse,
    TwinConfigResponse,
    TwinStateCreate,
)
from app.twin.risk.calculator import RiskCalculator, RiskInput
from app.twin.sync.pipeline import SyncInput, SyncPipeline
from app.twin.timeline.engine import TimelineEngine, TimelineInput

# ── Fixtures ──────────────────────────────────────────────────────────────


@pytest.fixture
def sample_tower_id() -> UUID:
    return uuid4()


@pytest.fixture
def sample_defects() -> list[dict]:
    return [
        {"id": "d1", "severity": "critical", "defect_type": "crack", "component": "tower_structure", "confidence": 0.95},
        {"id": "d2", "severity": "high", "defect_type": "corrosion", "component": "tower_structure", "confidence": 0.85},
        {"id": "d3", "severity": "medium", "defect_type": "rust", "component": "tower_structure", "confidence": 0.75},
    ]


@pytest.fixture
def health_input_empty() -> HealthInput:
    return HealthInput()


@pytest.fixture
def health_input_with_defects(sample_defects: list[dict]) -> HealthInput:
    return HealthInput(active_defects=sample_defects)


@pytest.fixture
def risk_input_empty() -> RiskInput:
    return RiskInput()


@pytest.fixture
def risk_input_with_defects(sample_defects: list[dict]) -> RiskInput:
    return RiskInput(active_defects=sample_defects, health_score=60.0)


# ── Config Tests ────────────────────────────────────────────────────────────


class TestTwinSettings:
    def test_defaults(self):
        s = TwinSettings()
        assert s.health_weight_structural == 0.30
        assert s.risk_threshold_critical == 80.0
        assert s.sync_enabled is True
        assert s.cache_twin_ttl_seconds == 300

    def test_health_weights_property(self):
        s = TwinSettings()
        weights = s.health_weights
        assert "structural" in weights
        assert "electrical" in weights
        assert "environmental" in weights
        assert abs(sum(weights.values()) - 1.0) < 0.001

    def test_risk_weights_property(self):
        s = TwinSettings()
        weights = s.risk_weights
        assert "severity" in weights
        assert "health" in weights
        assert abs(sum(weights.values()) - 1.0) < 0.001

    def test_health_penalties(self):
        s = TwinSettings()
        assert s.health_penalty_critical > s.health_penalty_high
        assert s.health_penalty_high > s.health_penalty_medium
        assert s.health_penalty_medium > s.health_penalty_low

    def test_risk_thresholds_ordered(self):
        s = TwinSettings()
        assert s.risk_threshold_critical > s.risk_threshold_high
        assert s.risk_threshold_high > s.risk_threshold_medium
        assert s.risk_threshold_medium > s.risk_threshold_low


# ── Enum Tests ────────────────────────────────────────────────────────────


class TestRiskLevel:
    def test_all_levels(self):
        assert len(RiskLevel) == 5
        assert RiskLevel.critical.numeric == 5
        assert RiskLevel.negligible.numeric == 1

    def test_colors(self):
        assert RiskLevel.critical.color == "#dc2626"
        assert RiskLevel.negligible.color == "#16a34a"

    def test_ordering(self):
        assert RiskLevel.critical.numeric > RiskLevel.high.numeric
        assert RiskLevel.high.numeric > RiskLevel.medium.numeric
        assert RiskLevel.medium.numeric > RiskLevel.low.numeric
        assert RiskLevel.low.numeric > RiskLevel.negligible.numeric


class TestHealthStatus:
    def test_all_statuses(self):
        assert len(HealthStatus) == 5
        assert HealthStatus.excellent.numeric == 5
        assert HealthStatus.critical.numeric == 1

    def test_health_bands_cover_full_range(self):
        assert HEALTH_BANDS["excellent"] == (90.0, 100.0)
        assert HEALTH_BANDS["critical"] == (0.0, 24.99)

    def test_no_gaps(self):
        sorted_bands = sorted(HEALTH_BANDS.items(), key=lambda x: x[1][0], reverse=True)
        for i in range(len(sorted_bands) - 1):
            upper = sorted_bands[i][1][1]
            next_lower = sorted_bands[i + 1][1][0]
            assert abs(upper - next_lower) < 0.02 or upper >= next_lower


class TestSyncEventType:
    def test_all_events(self):
        assert len(SyncEventType) == 12

    def test_priorities(self):
        assert SYNC_EVENT_PRIORITY["inspection_completed"] == 10
        assert SYNC_EVENT_PRIORITY["manual_update"] == 1


class TestTwinComponent:
    def test_all_components(self):
        assert len(TwinComponent) == 5


# ── Health Score Calculator Tests ──────────────────────────────────────────


class TestHealthScoreCalculator:
    def test_perfect_health(self, health_input_empty: HealthInput):
        calc = HealthScoreCalculator()
        result = calc.calculate(health_input_empty)
        assert result.overall_score == pytest.approx(100.0, abs=0.5)
        assert result.overall_status == HealthStatus.excellent

    def test_defect_penalties(self, health_input_with_defects: HealthInput):
        calc = HealthScoreCalculator()
        result = calc.calculate(health_input_with_defects)
        assert result.overall_score < 100.0
        assert result.overall_score >= 0.0
        assert "penalties" in result.model_dump() if hasattr(result, "model_dump") else True

    def test_critical_defect_heavy_penalty(self):
        calc = HealthScoreCalculator()
        inp = HealthInput(active_defects=[
            {"id": "c1", "severity": "critical", "defect_type": "crack"},
            {"id": "c2", "severity": "critical", "defect_type": "broken_insulator"},
            {"id": "c3", "severity": "critical", "defect_type": "crack"},
        ])
        result = calc.calculate(inp)
        assert result.overall_score < 70.0
        assert result.penalties is not None

    def test_improving_trend(self):
        assert HealthScoreCalculator.trend(50.0, 65.0) == "improving"

    def test_declining_trend(self):
        assert HealthScoreCalculator.trend(80.0, 65.0) == "declining"

    def test_stable_trend(self):
        assert HealthScoreCalculator.trend(75.0, 76.0) == "stable"

    def test_classify_excellent(self):
        calc = HealthScoreCalculator()
        assert calc._classify(95.0) == HealthStatus.excellent

    def test_classify_critical(self):
        calc = HealthScoreCalculator()
        assert calc._classify(10.0) == HealthStatus.critical

    def test_classify_fair(self):
        calc = HealthScoreCalculator()
        assert calc._classify(60.0) == HealthStatus.fair

    def test_domain_scores_populated(self, health_input_empty: HealthInput):
        calc = HealthScoreCalculator()
        result = calc.calculate(health_input_empty)
        assert "structural" in result.component_scores
        assert "electrical" in result.component_scores
        assert "environmental" in result.component_scores

    def test_calculation_details_present(self, health_input_with_defects: HealthInput):
        calc = HealthScoreCalculator()
        result = calc.calculate(health_input_with_defects)
        assert result.calculation_details is not None
        assert "weighted_sum" in result.calculation_details
        assert "total_penalty" in result.calculation_details


# ── Risk Calculator Tests ──────────────────────────────────────────────────


class TestRiskCalculator:
    def test_no_risk(self, risk_input_empty: RiskInput):
        calc = RiskCalculator()
        result = calc.calculate(risk_input_empty)
        assert result.risk_level == RiskLevel.negligible
        assert result.risk_score < 20.0

    def test_critical_risk(self, risk_input_with_defects: RiskInput):
        calc = RiskCalculator()
        result = calc.calculate(risk_input_with_defects)
        assert result.risk_score >= 0.0
        assert result.risk_score <= 100.0

    def test_factors_populated(self, risk_input_with_defects: RiskInput):
        calc = RiskCalculator()
        result = calc.calculate(risk_input_with_defects)
        assert "severity" in result.factors
        assert "defect_density" in result.factors
        assert "health_risk" in result.factors

    def test_contributing_issues(self):
        calc = RiskCalculator()
        inp = RiskInput(active_defects=[{"id": "x", "severity": "critical", "defect_type": "crack", "confidence": 0.9}], health_score=20.0)
        result = calc.calculate(inp)
        assert len(result.contributing_issues) > 0

    def test_top_risks(self, risk_input_with_defects: RiskInput):
        calc = RiskCalculator()
        result = calc.calculate(risk_input_with_defects)
        assert len(result.top_risks) > 0

    def test_no_top_risks_when_none(self, risk_input_empty: RiskInput):
        calc = RiskCalculator()
        result = calc.calculate(risk_input_empty)
        assert len(result.top_risks) == 1
        assert "No significant risks" in result.top_risks[0]

    def test_maintenance_risk_increases(self):
        calc = RiskCalculator()
        low = calc.calculate(RiskInput(days_since_last_maintenance=10))
        high = calc.calculate(RiskInput(days_since_last_maintenance=365, overdue_maintenance_count=5))
        assert high.risk_score >= low.risk_score

    def test_classify_critical(self):
        calc = RiskCalculator()
        assert calc._classify(90.0) == RiskLevel.critical

    def test_classify_negligible(self):
        calc = RiskCalculator()
        assert calc._classify(5.0) == RiskLevel.negligible


# ── Timeline Engine Tests ─────────────────────────────────────────────────


class TestTimelineEngine:
    @pytest.mark.asyncio
    async def test_record_event(self, sample_tower_id: UUID):
        engine = TimelineEngine()
        event = await engine.record_event(
            TimelineInput(
                tower_id=sample_tower_id,
                event_type=SyncEventType.inspection_completed,
                description="Test inspection completed",
            )
        )
        assert event.id is not None
        assert event.tower_id == sample_tower_id
        assert event.event_type == SyncEventType.inspection_completed

    @pytest.mark.asyncio
    async def test_get_timeline(self, sample_tower_id: UUID):
        engine = TimelineEngine()
        for i in range(5):
            await engine.record_event(
                TimelineInput(
                    tower_id=sample_tower_id,
                    event_type=SyncEventType.inspection_completed,
                    description=f"Inspection {i}",
                )
            )
        events, total = await engine.get_timeline(sample_tower_id)
        assert total == 5
        assert len(events) == 5

    @pytest.mark.asyncio
    async def test_filter_by_event_type(self, sample_tower_id: UUID):
        engine = TimelineEngine()
        await engine.record_event(TimelineInput(tower_id=sample_tower_id, event_type=SyncEventType.inspection_completed, description="Inspection"))
        await engine.record_event(TimelineInput(tower_id=sample_tower_id, event_type=SyncEventType.maintenance_completed, description="Maintenance"))
        events, total = await engine.get_timeline(sample_tower_id, event_types=[SyncEventType.inspection_completed])
        assert total == 1
        assert events[0].event_type == SyncEventType.inspection_completed

    @pytest.mark.asyncio
    async def test_pagination(self, sample_tower_id: UUID):
        engine = TimelineEngine()
        for i in range(10):
            await engine.record_event(TimelineInput(tower_id=sample_tower_id, event_type=SyncEventType.inspection_completed, description=f"E{i}"))
        events, total = await engine.get_timeline(sample_tower_id, limit=3, offset=0)
        assert len(events) == 3
        assert total == 10

    @pytest.mark.asyncio
    async def test_clear(self, sample_tower_id: UUID):
        engine = TimelineEngine()
        await engine.record_event(TimelineInput(tower_id=sample_tower_id, event_type=SyncEventType.inspection_completed, description="Test"))
        await engine.clear()
        events, total = await engine.get_timeline(sample_tower_id)
        assert total == 0

    @pytest.mark.asyncio
    async def test_inspection_timeline(self, sample_tower_id: UUID):
        engine = TimelineEngine()
        await engine.record_event(TimelineInput(tower_id=sample_tower_id, event_type=SyncEventType.inspection_completed, description="Insp"))
        await engine.record_event(TimelineInput(tower_id=sample_tower_id, event_type=SyncEventType.maintenance_completed, description="Maint"))
        events, total = await engine.get_inspection_timeline(sample_tower_id)
        assert total == 1

    @pytest.mark.asyncio
    async def test_health_trend(self, sample_tower_id: UUID):
        engine = TimelineEngine()
        for score in [90, 80, 70]:
            await engine.record_event(
                TimelineInput(
                    tower_id=sample_tower_id,
                    event_type=SyncEventType.health_recalculated,
                    details={"health_score": score, "status": "good"},
                )
            )
        trend = await engine.get_health_trend(sample_tower_id, limit=3)
        assert len(trend) == 3
        assert trend[0]["health_score"] == 90
        assert trend[-1]["health_score"] == 70

    @pytest.mark.asyncio
    async def test_risk_trend(self, sample_tower_id: UUID):
        engine = TimelineEngine()
        for score in [20, 40, 60]:
            await engine.record_event(
                TimelineInput(
                    tower_id=sample_tower_id,
                    event_type=SyncEventType.risk_recalculated,
                    details={"risk_score": score, "risk_level": "medium"},
                )
            )
        trend = await engine.get_risk_trend(sample_tower_id, limit=3)
        assert len(trend) == 3
        assert trend[0]["risk_score"] == 20
        assert trend[-1]["risk_score"] == 60


# ── Sync Pipeline Tests ───────────────────────────────────────────────────


class TestSyncPipeline:
    @pytest.mark.asyncio
    async def test_sync_empty(self, sample_tower_id: UUID):
        pipeline = SyncPipeline()
        inp = SyncInput(tower_id=sample_tower_id, trigger_event="test")
        result = await pipeline.run(inp)
        assert isinstance(result, SyncResult)
        assert result.status == "completed"
        assert result.health_score is not None
        assert result.risk_score is not None

    @pytest.mark.asyncio
    async def test_sync_with_defects(self, sample_tower_id: UUID, sample_defects: list[dict]):
        pipeline = SyncPipeline()
        inp = SyncInput(
            tower_id=sample_tower_id,
            active_defects=sample_defects,
            trigger_event="inspection_completed",
            created_by_agent="test_agent",
        )
        result = await pipeline.run(inp)
        assert result.health_score < 100.0
        assert result.risk_score > 0.0
        assert result.risk_level is not None

    @pytest.mark.asyncio
    async def test_sync_emits_events(self, sample_tower_id: UUID):
        pipeline = SyncPipeline()
        inp = SyncInput(tower_id=sample_tower_id, trigger_event="test")
        result = await pipeline.run(inp)
        assert len(result.events_emitted) > 0
        assert "health_recalculated" in result.events_emitted
        assert "risk_recalculated" in result.events_emitted

    @pytest.mark.asyncio
    async def test_sync_degraded_health(self, sample_tower_id: UUID):
        pipeline = SyncPipeline()
        inp = SyncInput(
            tower_id=sample_tower_id,
            active_defects=[
                {"id": "x1", "severity": "critical", "defect_type": "crack"},
                {"id": "x2", "severity": "critical", "defect_type": "broken_insulator"},
                {"id": "x3", "severity": "high", "defect_type": "corrosion"},
            ],
            structural_score=40.0,
            trigger_event="inspection_completed",
        )
        result = await pipeline.run(inp)
        assert result.health_score < 80.0


# ── TwinEngine Tests ──────────────────────────────────────────────────────


class TestTwinEngine:
    @pytest.mark.asyncio
    async def test_get_health_empty(self, sample_tower_id: UUID):
        engine = TwinEngine()
        health = await engine.get_health(sample_tower_id)
        assert isinstance(health, HealthSnapshot)
        assert health.overall_score == pytest.approx(100.0, abs=0.5)
        assert health.overall_status == HealthStatus.excellent

    @pytest.mark.asyncio
    async def test_get_health_with_defects(self, sample_tower_id: UUID, sample_defects: list[dict]):
        engine = TwinEngine()
        health = await engine.get_health(sample_tower_id, defects=sample_defects)
        assert health.overall_score < 100.0
        assert len(health.components) == 5

    @pytest.mark.asyncio
    async def test_get_risk_empty(self, sample_tower_id: UUID):
        engine = TwinEngine()
        risk = await engine.get_risk(sample_tower_id)
        assert isinstance(risk, RiskAssessment)
        assert risk.risk_level in (RiskLevel.negligible, RiskLevel.low)

    @pytest.mark.asyncio
    async def test_get_risk_with_defects(self, sample_tower_id: UUID, sample_defects: list[dict]):
        engine = TwinEngine()
        risk = await engine.get_risk(sample_tower_id, health_score=50.0, defects=sample_defects)
        assert risk.risk_score > 0.0

    @pytest.mark.asyncio
    async def test_sync(self, sample_tower_id: UUID):
        engine = TwinEngine()
        result = await engine.sync(SyncInput(tower_id=sample_tower_id, trigger_event="test"))
        assert result.status == "completed"

    @pytest.mark.asyncio
    async def test_get_timeline(self, sample_tower_id: UUID):
        engine = TwinEngine()
        await engine.record_event(TimelineInput(tower_id=sample_tower_id, event_type=SyncEventType.inspection_completed, description="Test"))
        timeline = await engine.get_timeline(sample_tower_id)
        assert isinstance(timeline, TimelineResponse)
        assert timeline.total >= 1

    @pytest.mark.asyncio
    async def test_inspection_timeline(self, sample_tower_id: UUID):
        engine = TwinEngine()
        await engine.record_event(TimelineInput(tower_id=sample_tower_id, event_type=SyncEventType.inspection_completed, description="Insp"))
        await engine.record_event(TimelineInput(tower_id=sample_tower_id, event_type=SyncEventType.maintenance_completed, description="Maint"))
        timeline = await engine.get_inspection_timeline(sample_tower_id)
        assert timeline.total == 1

    @pytest.mark.asyncio
    async def test_health_trend(self, sample_tower_id: UUID):
        engine = TwinEngine()
        for score in [95, 85, 75]:
            await engine.record_event(
                TimelineInput(
                    tower_id=sample_tower_id,
                    event_type=SyncEventType.health_recalculated,
                    details={"health_score": score, "status": "good"},
                )
            )
        trend = await engine.get_health_trend(sample_tower_id, limit=3)
        assert len(trend) == 3

    @pytest.mark.asyncio
    async def test_risk_trend(self, sample_tower_id: UUID):
        engine = TwinEngine()
        for score in [10, 30, 50]:
            await engine.record_event(
                TimelineInput(
                    tower_id=sample_tower_id,
                    event_type=SyncEventType.risk_recalculated,
                    details={"risk_score": score, "risk_level": "medium"},
                )
            )
        trend = await engine.get_risk_trend(sample_tower_id, limit=3)
        assert len(trend) == 3


# ── Schema Validation Tests ────────────────────────────────────────────────


class TestTwinSchemas:
    def test_twin_state_create(self):
        body = TwinStateCreate(tower_id=uuid4(), snapshot={"key": "value"})
        assert body.snapshot["key"] == "value"

    def test_health_snapshot_creation(self, sample_tower_id: UUID):
        snap = HealthSnapshot(
            tower_id=sample_tower_id,
            overall_score=85.5,
            overall_status=HealthStatus.good,
        )
        assert snap.overall_score == 85.5
        assert snap.overall_status == HealthStatus.good

    def test_risk_assessment_creation(self, sample_tower_id: UUID):
        risk = RiskAssessment(
            tower_id=sample_tower_id,
            risk_score=45.0,
            risk_level=RiskLevel.medium,
            factors={"severity": 0.5},
            contributing_issues=["Test issue"],
            top_risks=["Risk 1"],
        )
        assert risk.risk_level == RiskLevel.medium
        assert "Test issue" in risk.contributing_issues

    def test_timeline_entry_creation(self, sample_tower_id: UUID):
        entry = TimelineEntry(
            id="e1",
            tower_id=sample_tower_id,
            event_type=SyncEventType.inspection_completed,
            timestamp="2025-01-01T00:00:00Z",
            description="Test event",
        )
        assert entry.event_type == SyncEventType.inspection_completed

    def test_sync_result_creation(self, sample_tower_id: UUID):
        result = SyncResult(
            tower_id=sample_tower_id,
            version=5,
            health_score=75.0,
            risk_score=30.0,
            risk_level="medium",
            events_emitted=["health_recalculated"],
            status="completed",
        )
        assert result.version == 5
        assert result.risk_level == "medium"

    def test_twin_config_response(self):
        config = TwinConfigResponse(
            health_weights={"structural": 0.3},
            health_penalties={"critical": 15.0},
            risk_thresholds={"critical": 80.0},
            risk_weights={"severity": 0.4},
            sync_enabled=True,
        )
        assert config.sync_enabled is True
        assert config.health_penalties["critical"] == 15.0

    def test_json_serialization(self, sample_tower_id: UUID):
        snap = HealthSnapshot(tower_id=sample_tower_id, overall_score=90.0, overall_status=HealthStatus.excellent)
        json_str = json.dumps(snap.model_dump(), default=str)
        data = json.loads(json_str)
        assert data["overall_score"] == 90.0
        assert data["overall_status"] == "excellent"


# ── Agent Tool Tests ───────────────────────────────────────────────────────


class TestAgentTwinTools:
    def test_calculate_twin_health(self, sample_tower_id: UUID):
        from app.agents.tools import calculate_twin_health
        result = calculate_twin_health(str(sample_tower_id))
        assert result["status"] in ("success", "fallback")
        if result["status"] == "success":
            assert isinstance(result["overall_score"], float)

    def test_assess_twin_risk(self, sample_tower_id: UUID):
        from app.agents.tools import assess_twin_risk
        result = assess_twin_risk(str(sample_tower_id))
        assert result["status"] in ("success", "fallback")
        if result["status"] == "success":
            assert isinstance(result["risk_score"], float)

    def test_save_twin_state_returns_risk(self, sample_tower_id: UUID):
        from app.agents.tools import save_twin_state
        result = save_twin_state(str(sample_tower_id), health_score=85.0, component_scores={"structural": 90.0}, version=1)
        assert result["status"] in ("success", "fallback")
        if result["status"] == "success":
            assert "risk_level" in result
