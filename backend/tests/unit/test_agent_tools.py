"""Unit tests for agent tool functions."""

from app.agents.tools import (
    analyze_tower_image,
    assess_mission_safety,
    calculate_risk_score,
    create_approval_request,
    generate_executive_summary,
    get_tower_by_id,
    get_weather_for_location,
    send_notification,
)


class TestDatabaseTools:
    def test_get_tower_by_id_returns_tower(self):
        result = get_tower_by_id("test-uuid")
        assert result["status"] == "success"
        assert "tower" in result
        assert result["tower"]["id"] == "test-uuid"

    def test_get_tower_defects_returns_list(self):
        from app.agents.tools import get_tower_defects
        result = get_tower_defects("test-uuid")
        assert result["status"] == "success"
        assert "defects" in result

    def test_save_inspection_result_succeeds(self):
        from app.agents.tools import save_inspection_result
        result = save_inspection_result(
            tower_id="test-uuid",
            summary="Test inspection",
            severity="medium",
            defect_count=3,
        )
        assert result["status"] == "success"
        assert "inspection_id" in result


class TestWeatherTools:
    def test_get_weather_for_location_returns_conditions(self):
        result = get_weather_for_location(40.7128, -74.0060)
        assert result["status"] == "success"
        assert "temperature_c" in result
        assert "is_safe_for_flight" in result

    def test_assess_mission_safety_safe_conditions(self):
        result = assess_mission_safety(
            wind_speed_kmh=15.0,
            visibility_km=10.0,
            precipitation_pct=10.0,
            tower_height=120.0,
        )
        assert result["status"] == "success"
        assert result["is_safe"] is True

    def test_assess_mission_safety_high_wind(self):
        result = assess_mission_safety(
            wind_speed_kmh=35.0,
            visibility_km=10.0,
            precipitation_pct=10.0,
            tower_height=120.0,
        )
        assert result["is_safe"] is False
        assert "wind_too_high" in result["restrictions"]

    def test_assess_mission_safety_low_visibility(self):
        result = assess_mission_safety(
            wind_speed_kmh=10.0,
            visibility_km=1.0,
            precipitation_pct=10.0,
            tower_height=120.0,
        )
        assert result["is_safe"] is False
        assert "low_visibility" in result["restrictions"]

    def test_assess_mission_safety_high_precipitation(self):
        result = assess_mission_safety(
            wind_speed_kmh=10.0,
            visibility_km=10.0,
            precipitation_pct=80.0,
            tower_height=120.0,
        )
        assert result["is_safe"] is False
        assert "high_precipitation_risk" in result["restrictions"]


class TestImageTools:
    def test_analyze_tower_image_returns_defects(self):
        result = analyze_tower_image(
            image_gcs_path="gs://bucket/test.jpg",
            tower_id="test-uuid",
        )
        assert result["status"] in ("success", "fallback")
        assert "defects_found" in result
        assert len(result["defects_found"]) > 0
        assert result["defects_found"][0]["confidence_score"] >= 0.6


class TestRiskTools:
    def test_calculate_risk_score_critical(self):
        result = calculate_risk_score(
            defect_count=10,
            severity="critical",
            health_score=30.0,
            weather_risk=0.5,
            maintenance_overdue=True,
        )
        assert result["status"] == "success"
        assert result["risk_level"] in ("critical", "high")

    def test_calculate_risk_score_low(self):
        result = calculate_risk_score(
            defect_count=1,
            severity="low",
            health_score=95.0,
            weather_risk=0.1,
            maintenance_overdue=False,
        )
        assert result["status"] == "success"
        assert result["risk_level"] == "low"


class TestReportTools:
    def test_generate_executive_summary_includes_key_metrics(self):
        result = generate_executive_summary(
            inspection_summary="Found 2 defects.",
            health_score=78.5,
            defect_count=2,
            risk_level="medium",
            recommendations=["Repair antenna", "Schedule cleaning"],
        )
        assert result["status"] == "success"
        summary = result["executive_summary"]
        assert "Health Score" in summary
        assert "78.5" in summary
        assert "Risk Level" in summary
        assert "Repair antenna" in summary


class TestNotificationTools:
    def test_send_notification_succeeds(self):
        result = send_notification(
            user_id="test-user",
            title="Test",
            message="Test notification",
            notification_type="test",
        )
        assert result["status"] == "success"

    def test_create_approval_request_returns_pending(self):
        result = create_approval_request(
            action_type="maintenance",
            description="Replace corroded antenna mount",
            justification="Critical corrosion detected, risk of structural failure",
            risk_level="critical",
            requested_by="vision_inspector",
            requires_immediate=True,
        )
        assert result["status"] == "pending"
