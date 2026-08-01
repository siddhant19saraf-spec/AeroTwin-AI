"""Phase D8 tests — executive intelligence, reports, exports, schedules, copilot."""

import asyncio
import json
import uuid
from datetime import UTC, date, datetime, timedelta

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.copilot.invoke import ask_executive_copilot
from app.agents.executive.copilot_analyzer import analyze_executive_question
from app.executive.reports import (
    REPORT_TYPES,
    build_report_context,
    normalize_report_type,
    template_for,
    title_for,
)
from app.executive.service import ExecutiveService, normalize_dimension, normalize_period
from app.models.defect import Defect
from app.models.digital_twin import DigitalTwinState
from app.models.inspection import Inspection
from app.models.mission import Mission
from app.models.tower import Tower
from app.services.schedule_planner import compute_next_run, period_for_cadence

NOW = datetime(2026, 7, 15, 12, 0, 0, tzinfo=UTC)


@pytest_asyncio.fixture
async def seeded_db(db_session: AsyncSession) -> AsyncSession:
    """Seed one tower with a mission, inspection, and defect."""
    tower = Tower(
        id=uuid.UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"),
        name="Tower-001",
        tower_type="lattice",
        latitude=40.7128,
        longitude=-74.0060,
        height=120.5,
        region="us-east",
        status="active",
    )
    db_session.add(tower)
    mission = Mission(
        id=uuid.UUID("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"),
        tower_id=tower.id,
        name="Mission-001",
        status="completed",
        waypoints=[{"lat": 40.7, "lng": -74.0}],
        flight_params={"risk_factors": ["wind"]},
        drone_type="DJI-M300",
        started_at=NOW - timedelta(hours=2),
        completed_at=NOW - timedelta(hours=1, minutes=30),
    )
    db_session.add(mission)
    inspection = Inspection(
        id=uuid.UUID("cccccccc-cccc-4ccc-8ccc-cccccccccccc"),
        mission_id=mission.id,
        tower_id=tower.id,
        status="completed",
        agent_summary="Found rust on cross-arm.",
        severity="high",
        total_defects=1,
        completed_at=NOW - timedelta(hours=1),
    )
    db_session.add(inspection)
    db_session.add(Defect(
        id=uuid.UUID("dddddddd-dddd-4ddd-8ddd-dddddddddddd"),
        inspection_id=inspection.id,
        tower_id=tower.id,
        component="cross-arm",
        defect_type="corrosion",
        severity="high",
        confidence_score=0.92,
        status="open",
    ))
    db_session.add(DigitalTwinState(
        id=uuid.UUID("eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee"),
        tower_id=tower.id,
        version=1,
        snapshot={"components": {}},
        health_score=87.3,
        risk_score=24.0,
        risk_level="low",
        created_by_agent="digital_twin",
        created_at=NOW - timedelta(hours=1),
    ))
    await db_session.commit()
    return db_session


# ── ExecutiveService ─────────────────────────────────────────────────

class TestExecutiveService:
    async def test_dashboard_summary_shape(self, seeded_db):
        svc = ExecutiveService(seeded_db)
        dash = await svc.get_dashboard_summary()
        kpi_keys = {k.key for k in dash.kpis}
        assert kpi_keys >= {
            "fleet_health", "asset_health", "mission_success", "critical_assets",
            "inspection_coverage", "maintenance_backlog", "risk_score", "system_availability",
        }
        assert dash.fleet["active_towers"] == 1
        assert dash.fleet["open_defects"] == 1
        assert "fleet_health_trend" in dash.series
        assert dash.series["fleet_health_trend"]

    async def test_dashboard_ignores_soft_deleted_towers(self, db_session):
        tower = Tower(
            name="Gone", tower_type="monopole", latitude=1, longitude=2,
            height=50, region="eu", status="decommissioned",
        )
        db_session.add(tower)
        await db_session.flush()
        await db_session.execute(
            Tower.__table__.update()
            .where(Tower.id == tower.id)
            .values(deleted_at=NOW)
        )
        await db_session.commit()
        dash = await ExecutiveService(db_session).get_dashboard_summary()
        assert dash.fleet["active_towers"] == 0

    async def test_analytics_all_periods_and_dimensions(self, seeded_db):
        svc = ExecutiveService(seeded_db)
        expected_totals = {"missions": 1, "inspections": 1, "failures": 1, "maintenance": 0}
        for period in ("daily", "weekly", "monthly", "quarterly", "yearly"):
            for dim, expected in expected_totals.items():
                report = await svc.get_analytics(period, dim)
                assert report.period == period
                assert report.dimension == dim
                assert report.total == expected
                assert report.series
                assert report.summary

    async def test_analytics_total_reflects_seeded_mission(self, seeded_db):
        report = await ExecutiveService(seeded_db).get_analytics("monthly", "missions")
        assert report.total == 1

    async def test_risk_matrix_structure(self, seeded_db):
        matrix = await ExecutiveService(seeded_db).get_risk_matrix()
        assert len(matrix.cells) == len(matrix.probabilities) * len(matrix.impacts) == 16
        assert matrix.summary["total_towers"] == 1
        assert matrix.summary["low_risk"] == 1

    async def test_asset_ranking(self, seeded_db):
        rows = await ExecutiveService(seeded_db).get_asset_ranking()
        assert len(rows) == 1
        assert rows[0].health_score == 87.3
        assert rows[0].risk_level == "low"
        assert rows[0].open_defects == 1

    async def test_insights_deterministic(self, seeded_db):
        svc = ExecutiveService(seeded_db)
        a = await svc.get_dashboard_summary(source="t1")
        b = await svc.get_dashboard_summary(source="t2")
        assert a.insights == b.insights
        valid_types = {"positive", "negative", "warning", "info", "action"}
        assert all(i["type"] in valid_types for i in a.insights)
        # 87.3 fleet health, no backlog/degraded assets -> positive posture
        assert any(i["type"] == "positive" for i in a.insights)

    def test_normalizers(self):
        assert normalize_period("Monthly") == "monthly"
        assert normalize_period("quarter") == "quarterly"
        assert normalize_period("annual") == "yearly"
        assert normalize_dimension("failures") == "failures"
        assert normalize_report_type("INSPECTION") == "inspection"
        assert normalize_report_type("bogus") == "executive"


# ── Schedule planner ────────────────────────────────────────────────

class TestSchedulePlanner:
    def test_compute_next_run_daily(self):
        nxt = compute_next_run("daily", NOW)
        assert nxt.date() == NOW.date() + timedelta(days=1)
        assert nxt.hour == 6

    def test_compute_next_run_weekly_is_monday(self):
        nxt = compute_next_run("weekly", NOW)  # NOW is a Wednesday
        assert nxt.weekday() == 0  # Monday

    def test_compute_next_run_monthly(self):
        nxt = compute_next_run("monthly", NOW)
        assert nxt.day == 1
        assert nxt.month == 8

    def test_compute_next_run_yearly_rolls_year(self):
        nxt = compute_next_run("yearly", NOW)
        assert nxt.year == 2027 and nxt.month == 1 and nxt.day == 1

    def test_period_for_cadence(self):
        start, end = period_for_cadence("monthly", NOW)
        assert start.day == 1
        assert end == NOW


# ── Report assembly & exporter ──────────────────────────────────────

class TestReportAssembly:
    async def test_build_all_contexts(self, seeded_db):
        for rtype in REPORT_TYPES:
            ctx = await build_report_context(seeded_db, rtype, report_id=str(uuid.uuid4()))
            assert ctx["report_type"] == rtype
            assert ctx["status"] == "Final"
            assert ctx["generated_at"]
            assert "data" in ctx

    async def test_inspection_context_has_defect(self, seeded_db):
        ctx = await build_report_context(
            seeded_db, "inspection",
            tower_id=uuid.UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"),
        )
        assert ctx["data"]["defect_count"] == 1
        assert ctx["data"]["severity"] == "high"
        assert ctx["data"]["severity_breakdown"]["high"] == 1

    async def test_compliance_context_flags_open_defects(self, seeded_db):
        ctx = await build_report_context(seeded_db, "compliance")
        assert ctx["data"]["compliance_status"] == "non_compliant"
        assert ctx["data"]["violation_count"] >= 1

    async def test_executive_context_kpis(self, seeded_db):
        ctx = await build_report_context(
            seeded_db, "executive",
            date_from=date(2026, 6, 1), date_to=date(2026, 7, 1),
        )
        assert ctx["kpis"]
        assert ctx["analytics"] is not None
        assert ctx["fleet"]["active_towers"] == 1

    def test_template_and_title_maps(self):
        assert template_for("inspection") == "inspection_report.html"
        assert template_for("bogus") == "executive_report.html"
        assert "Report" in title_for("fleet")


class TestExporter:
    def test_csv_export(self):
        from app.executive.exporter import export_bytes
        data = [{"a": 1, "b": [1, 2]}, {"a": 2, "b": []}]
        raw, ct = export_bytes(data, "csv")
        text = raw.decode()
        assert "a,b" in text
        assert ct == "text/csv"

    def test_json_export(self):
        from app.executive.exporter import export_bytes
        raw, ct = export_bytes({"k": "v"}, "json")
        assert json.loads(raw) == {"k": "v"}
        assert ct == "application/json"

    def test_xlsx_export(self):
        from app.executive.exporter import export_bytes
        raw, ct = export_bytes([{"x": 1, "y": 2}], "xlsx")
        assert raw.startswith(b"PK")
        assert ct == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    def test_unsupported_format(self):
        from app.executive.exporter import ExportError, export_bytes
        with pytest.raises(ExportError):
            export_bytes({}, "docx")

    def test_save_load_roundtrip(self, tmp_path, monkeypatch):
        from app.executive.exporter import load_export, save_export
        monkeypatch.chdir(tmp_path)
        path = save_export(b"hello", "json", "abc123")
        assert load_export(path) == b"hello"
        assert load_export("missing.json") is None


# ── Copilot ─────────────────────────────────────────────────────────

class TestCopilot:
    def test_analyzer_routes_by_keyword(self, seeded_db):
        async def _go():
            svc = ExecutiveService(seeded_db)
            dash = await svc.get_dashboard_summary()
            return await svc.build_copilot_context("monthly")

        context = asyncio.run(_go())
        resp = analyze_executive_question("What are the key risks in the fleet?", context)
        assert "risk" in resp["summary"].lower()
        assert resp["key_findings"]
        assert resp["business_risks"]
        assert resp["recommended_actions"]

    def test_analyzer_mission_route(self, seeded_db):
        async def _go():
            svc = ExecutiveService(seeded_db)
            dash = await svc.get_dashboard_summary()
            return await svc.build_copilot_context("monthly")

        context = asyncio.run(_go())
        resp = analyze_executive_question("How did missions perform this month?", context)
        assert "mission" in resp["summary"].lower()

    def test_invoke_falls_back_to_analyzer(self, seeded_db):
        async def _go():
            svc = ExecutiveService(seeded_db)
            context = await svc.build_copilot_context("monthly")
            return await ask_executive_copilot("Any maintenance backlog?", context)

        resp = asyncio.run(_go())
        assert resp is not None
        assert resp["summary"]


# ── API endpoints ───────────────────────────────────────────────────

class TestExecutiveAPI:
    @pytest_asyncio.fixture
    async def api_client(self, seeded_db: AsyncSession) -> AsyncClient:
        from app.dependencies import get_db_session
        from app.main import create_application

        app = create_application()

        async def override_get_db():
            yield seeded_db

        app.dependency_overrides[get_db_session] = override_get_db
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            yield ac
        app.dependency_overrides.clear()

    async def test_dashboard_endpoint(self, api_client):
        r = await api_client.get("/api/v1/executive/dashboard")
        assert r.status_code == 200
        body = r.json()
        assert body["fleet"]["active_towers"] == 1
        assert body["kpis"]

    async def test_analytics_endpoint(self, api_client):
        r = await api_client.get("/api/v1/executive/analytics?period=daily&dimension=missions")
        assert r.status_code == 200
        assert r.json()["total"] == 1

    async def test_risk_matrix_endpoint(self, api_client):
        r = await api_client.get("/api/v1/executive/risk-matrix")
        assert r.status_code == 200
        assert len(r.json()["cells"]) == 16

    async def test_insights_endpoint(self, api_client):
        r = await api_client.get("/api/v1/executive/insights")
        assert r.status_code == 200
        assert r.json()["insights"]

    async def test_copilot_endpoint(self, api_client):
        r = await api_client.post(
            "/api/v1/executive/copilot/ask",
            json={"question": "What are the key risks?"},
        )
        assert r.status_code == 200
        assert r.json()["summary"]

    async def test_reports_list_empty(self, api_client):
        r = await api_client.get("/api/v1/executive/reports")
        assert r.status_code == 200
        assert r.json()["total"] == 0

    async def test_export_lifecycle(self, api_client):
        r = await api_client.post(
            "/api/v1/executive/exports",
            json={"report_type": "executive", "format": "json"},
        )
        assert r.status_code == 200
        job_id = r.json()["id"]
        assert r.json()["status"] == "pending"
        status = await api_client.get(f"/api/v1/executive/exports/{job_id}")
        assert status.status_code == 200
        assert status.json()["id"] == job_id

    async def test_schedule_crud(self, api_client):
        r = await api_client.post(
            "/api/v1/executive/schedules",
            json={"name": "Weekly exec", "report_type": "executive", "cadence": "weekly"},
        )
        assert r.status_code == 200
        sid = r.json()["id"]
        assert r.json()["next_run_at"]
        listing = await api_client.get("/api/v1/executive/schedules")
        assert listing.status_code == 200
        assert len(listing.json()) == 1
        deleted = await api_client.delete(f"/api/v1/executive/schedules/{sid}")
        assert deleted.status_code == 200
        assert (await api_client.get("/api/v1/executive/schedules")).json() == []

    async def test_legacy_reports_route(self, api_client):
        r = await api_client.get("/api/v1/reports/")
        assert r.status_code == 200
        assert "total" in r.json()

    async def test_schedule_repository_due(self, seeded_db):
        from app.models.executive import ScheduledReport
        from app.repositories import ScheduledReportRepository

        seeded_db.add(ScheduledReport(
            id=uuid.uuid4(), name="Due", report_type="executive",
            cadence="daily", format="pdf", enabled=True,
            next_run_at=NOW - timedelta(hours=1),
        ))
        seeded_db.add(ScheduledReport(
            id=uuid.uuid4(), name="Future", report_type="executive",
            cadence="weekly", format="pdf", enabled=True,
            next_run_at=NOW + timedelta(days=7),
        ))
        seeded_db.add(ScheduledReport(
            id=uuid.uuid4(), name="Disabled", report_type="executive",
            cadence="daily", format="pdf", enabled=False,
            next_run_at=NOW - timedelta(hours=1),
        ))
        await seeded_db.commit()

        due = await ScheduledReportRepository(seeded_db).list_due(NOW)
        assert len(due) == 1
        assert due[0].name == "Due"
