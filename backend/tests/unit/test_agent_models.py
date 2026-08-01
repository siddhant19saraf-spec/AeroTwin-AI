"""Unit tests for agent shared models."""

from uuid import UUID

import pytest
from pydantic import ValidationError

from app.agents.shared.models import (
    AgentContext,
    ApprovalRequest,
    DefectFinding,
    ExecutiveReport,
    InspectionRequest,
    InspectionResult,
    MaintenancePrediction,
    MissionPlan,
    SafetyAssessment,
    TwinState,
    WeatherReport,
)


class TestInspectionRequest:
    def test_valid_request(self):
        req = InspectionRequest(
            tower_id="550e8400-e29b-41d4-a716-446655440000",
            image_gcs_paths=["gs://bucket/img1.jpg"],
        )
        assert req.tower_id == UUID("550e8400-e29b-41d4-a716-446655440000")
        assert req.priority == "normal"

    def test_default_priority(self):
        req = InspectionRequest(
            tower_id="550e8400-e29b-41d4-a716-446655440000",
        )
        assert req.priority == "normal"

    def test_invalid_uuid_raises(self):
        with pytest.raises(ValidationError):
            InspectionRequest(tower_id="not-a-uuid")


class TestDefectFinding:
    def test_valid_defect(self):
        d = DefectFinding(
            component="antenna",
            defect_type="corrosion",
            severity="high",
            confidence_score=0.85,
        )
        assert d.confidence_score == 0.85
        assert d.severity == "high"

    def test_confidence_out_of_range(self):
        with pytest.raises(ValidationError):
            DefectFinding(
                component="antenna",
                defect_type="corrosion",
                severity="high",
                confidence_score=1.5,
            )


class TestMissionPlan:
    def test_default_safe_to_fly(self):
        plan = MissionPlan(tower_id="550e8400-e29b-41d4-a716-446655440000")
        assert plan.is_safe_to_fly is True

    def test_with_waypoints(self):
        plan = MissionPlan(
            tower_id="550e8400-e29b-41d4-a716-446655440000",
            waypoints=[{"lat": 40.71, "lng": -74.00, "alt": 100}],
            flight_altitude_m=120.0,
            estimated_duration_min=30,
        )
        assert len(plan.waypoints) == 1


class TestTwinState:
    def test_health_score_bounds(self):
        with pytest.raises(ValidationError):
            TwinState(
                tower_id="550e8400-e29b-41d4-a716-446655440000",
                health_score=150,
            )

    def test_valid_twin_state(self):
        ts = TwinState(
            tower_id="550e8400-e29b-41d4-a716-446655440000",
            health_score=85.5,
            component_scores={"antenna": 90.0, "structure": 80.0},
        )
        assert ts.health_score == 85.5
        assert ts.component_scores["antenna"] == 90.0


class TestMaintenancePrediction:
    def test_failure_probability_bounds(self):
        with pytest.raises(ValidationError):
            MaintenancePrediction(
                tower_id="550e8400-e29b-41d4-a716-446655440000",
                component="antenna",
                failure_probability=1.5,
            )


class TestWeatherReport:
    def test_default_safe_for_flight(self):
        wr = WeatherReport(tower_id="550e8400-e29b-41d4-a716-446655440000")
        assert wr.is_safe_for_flight is True

    def test_deterioration_factor_bounds(self):
        with pytest.raises(ValidationError):
            WeatherReport(
                tower_id="550e8400-e29b-41d4-a716-446655440000",
                deterioration_factor=1.5,
            )


class TestSafetyAssessment:
    def test_default_compliant(self):
        sa = SafetyAssessment(tower_id="550e8400-e29b-41d4-a716-446655440000")
        assert sa.compliance_status == "compliant"
        assert sa.is_approved is True


class TestExecutiveReport:
    def test_generated_at_default(self):
        er = ExecutiveReport(tower_id="550e8400-e29b-41d4-a716-446655440000")
        assert er.generated_at is not None

    def test_with_nested_data(self):
        er = ExecutiveReport(
            tower_id="550e8400-e29b-41d4-a716-446655440000",
            inspection_result=InspectionResult(
                tower_id="550e8400-e29b-41d4-a716-446655440000",
                total_images_analyzed=5,
                total_defects_found=3,
            ),
            key_findings=["Corrosion on antenna mount"],
            recommendations=["Schedule maintenance"],
        )
        assert er.inspection_result is not None
        assert er.inspection_result.total_images_analyzed == 5


class TestApprovalRequest:
    def test_default_pending(self):
        ar = ApprovalRequest(
            action_id="act-001",
            action_type="maintenance",
            description="Replace antenna",
            justification="Critical defect",
            risk_level="high",
            requested_by_agent="vision_inspector",
        )
        assert ar.approved is None


class TestAgentContext:
    def test_default_status(self):
        from app.agents.shared.models import InspectionRequest
        ctx = AgentContext(
            workflow_id="wf-001",
            request=InspectionRequest(
                tower_id="550e8400-e29b-41d4-a716-446655440000",
            ),
        )
        assert ctx.status == "pending"
        assert len(ctx.errors) == 0
