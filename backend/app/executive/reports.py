"""Report assembly — builds context data for report templates and exports."""

from datetime import UTC, date, datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.executive.service import ExecutiveService

REPORT_TYPES = ("inspection", "mission", "maintenance", "executive", "compliance", "fleet")

TEMPLATE_MAP = {
    "inspection": "inspection_report.html",
    "mission": "mission_report.html",
    "maintenance": "maintenance_report.html",
    "executive": "executive_report.html",
    "compliance": "compliance_report.html",
    "fleet": "fleet_report.html",
}

TITLE_MAP = {
    "inspection": "Inspection Report",
    "mission": "Mission Report",
    "maintenance": "Maintenance Report",
    "executive": "Executive Report",
    "compliance": "Compliance Report",
    "fleet": "Fleet Report",
}

COMPLIANCE_RULES = [
    {"name": "Critical defect resolution", "requirement": "All critical defects must have a resolution plan within 7 days."},
    {"name": "High severity review", "requirement": "High-severity defects must be reviewed within 30 days."},
    {"name": "Inspection cadence", "requirement": "Inspections should be performed at least quarterly."},
    {"name": "Weather gate", "requirement": "Weather conditions must be safe before any mission proceeds."},
]


def normalize_report_type(report_type: str) -> str:
    """Map aliases to canonical report types."""
    return report_type.lower() if report_type.lower() in REPORT_TYPES else "executive"


def template_for(report_type: str) -> str:
    return TEMPLATE_MAP.get(normalize_report_type(report_type), "executive_report.html")


def title_for(report_type: str, period_start: date | None = None, period_end: date | None = None) -> str:
    base = TITLE_MAP.get(normalize_report_type(report_type), "Executive Report")
    if period_start and period_end:
        return f"{base} — {period_start.isoformat()} to {period_end.isoformat()}"
    return base


def base_context(
    report_id: str,
    report_type: str,
    tower_id: str | None = None,
    period_start: date | None = None,
    period_end: date | None = None,
) -> dict:
    return {
        "report_id": report_id,
        "report_type": report_type,
        "tower_id": tower_id,
        "period_start": period_start.isoformat() if period_start else None,
        "period_end": period_end.isoformat() if period_end else None,
        "generated_at": datetime.now(UTC).isoformat(),
        "status": "Final",
    }


async def build_report_context(
    session: AsyncSession,
    report_type: str,
    tower_id: UUID | None = None,
    tower_ids: list[UUID] | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    report_id: str | None = None,
) -> dict:
    """Assemble the full context dict for a report type.

    Used by the report API, Celery tasks, and ADK report tools so all
    report paths share identical data assembly.
    """
    report_type = normalize_report_type(report_type)
    rid = report_id or str(UUID(int=0))

    if report_type == "inspection":
        context = await _inspection_context(session, tower_id, date_from, date_to)
    elif report_type == "mission":
        context = await _mission_context(session, tower_id, date_from, date_to)
    elif report_type == "maintenance":
        context = await _maintenance_context(session, tower_id, date_from, date_to)
    elif report_type == "compliance":
        context = await _compliance_context(session, tower_id)
    elif report_type == "fleet":
        context = await _fleet_context(session, tower_ids)
    else:
        context = await _executive_context(session, date_from, date_to)

    context.update(base_context(rid, report_type, str(tower_id) if tower_id else None, date_from, date_to))
    context["data"] = context.get("data") or context
    return context


async def _tower_meta(session: AsyncSession, tower_id: UUID | None) -> dict | None:
    if not tower_id:
        return None
    from sqlalchemy import select

    from app.models.tower import Tower
    result = await session.execute(select(Tower).where(Tower.id == tower_id))
    tower = result.scalar_one_or_none()
    if tower is None:
        return None
    return {
        "id": str(tower.id),
        "name": tower.name,
        "region": tower.region,
        "tower_type": tower.tower_type,
        "status": tower.status,
        "height": float(tower.height) if tower.height is not None else None,
    }


async def _inspection_context(
    session: AsyncSession, tower_id: UUID | None, date_from: date | None, date_to: date | None
) -> dict:
    from sqlalchemy import select

    from app.models.defect import Defect
    from app.models.inspection import Inspection

    data: dict = {"tower": await _tower_meta(session, tower_id)}
    stmt = select(Inspection).order_by(Inspection.created_at.desc()).limit(1)
    if tower_id:
        stmt = stmt.where(Inspection.tower_id == tower_id)
    result = await session.execute(stmt)
    inspection = result.scalar_one_or_none()

    defects: list[dict] = []
    severity_breakdown: dict[str, int] = {}
    if inspection is not None:
        dresult = await session.execute(
            select(Defect).where(Defect.inspection_id == inspection.id)
        )
        for d in dresult.scalars().all():
            defects.append({
                "component": d.component,
                "defect_type": d.defect_type,
                "severity": d.severity,
                "confidence_score": float(d.confidence_score) if d.confidence_score is not None else None,
                "status": d.status,
            })
            severity_breakdown[d.severity] = severity_breakdown.get(d.severity, 0) + 1

    data.update({
        "summary": inspection.agent_summary if inspection else None,
        "severity": inspection.severity if inspection else None,
        "defect_count": len(defects),
        "images_analyzed": inspection.total_defects if inspection else 0,
        "defects": defects,
        "severity_breakdown": severity_breakdown,
    })
    return {"data": data}


async def _mission_context(
    session: AsyncSession, tower_id: UUID | None, date_from: date | None, date_to: date | None
) -> dict:
    from sqlalchemy import select

    from app.models.mission import Mission

    stmt = select(Mission).order_by(Mission.created_at.desc()).limit(1)
    if tower_id:
        stmt = stmt.where(Mission.tower_id == tower_id)
    result = await session.execute(stmt)
    mission = result.scalar_one_or_none()

    if mission is None:
        return {"data": {"summary": "No missions recorded for this asset."}}

    waypoints = mission.waypoints if isinstance(mission.waypoints, list) else []
    data = {
        "mission_name": mission.name,
        "status": mission.status,
        "drone_type": mission.drone_type,
        "waypoint_count": len(waypoints),
        "waypoints": waypoints,
        "duration_min": None,
        "risk_factors": [],
        "weather": None,
        "summary": f"Mission '{mission.name}' with status {mission.status}.",
    }
    flight_params = mission.flight_params if isinstance(mission.flight_params, dict) else {}
    if mission.started_at and mission.completed_at:
        duration = (mission.completed_at - mission.started_at).total_seconds() / 60
        data["duration_min"] = round(duration, 1)
    if flight_params.get("risk_factors"):
        data["risk_factors"] = flight_params["risk_factors"]
    return {"data": data}


async def _maintenance_context(
    session: AsyncSession, tower_id: UUID | None, date_from: date | None, date_to: date | None
) -> dict:
    from sqlalchemy import select

    from app.models.maintenance import MaintenancePrediction

    stmt = select(MaintenancePrediction).order_by(MaintenancePrediction.generated_at.desc()).limit(100)
    if tower_id:
        stmt = stmt.where(MaintenancePrediction.tower_id == tower_id)
    result = await session.execute(stmt)
    predictions = list(result.scalars().all())

    rows = []
    critical = high = 0
    component_breakdown: dict[str, int] = {}
    risk_scores = []
    for p in predictions:
        rows.append({
            "component": p.component,
            "rul_days": p.rul_days,
            "risk_score": float(p.risk_score) if p.risk_score is not None else None,
            "confidence": float(p.confidence) if p.confidence is not None else None,
            "next_recommended_date": p.next_recommended_date.isoformat() if p.next_recommended_date else None,
        })
        if p.risk_score is not None:
            score = float(p.risk_score)
            risk_scores.append(score)
            if score >= 80:
                critical += 1
            elif score >= 60:
                high += 1
        component_breakdown[p.component] = component_breakdown.get(p.component, 0) + 1

    data = {
        "prediction_count": len(predictions),
        "critical_count": critical,
        "high_count": high,
        "avg_risk": round(sum(risk_scores) / len(risk_scores), 1) if risk_scores else None,
        "predictions": rows,
        "component_breakdown": component_breakdown,
        "summary": (
            f"{len(predictions)} maintenance predictions; {critical} critical, {high} high priority."
            if predictions else "No maintenance predictions recorded."
        ),
    }
    return {"data": data}


async def _compliance_context(session: AsyncSession, tower_id: UUID | None) -> dict:
    from sqlalchemy import select

    from app.models.defect import Defect

    stmt = select(Defect).where(Defect.status == "open")
    if tower_id:
        stmt = stmt.where(Defect.tower_id == tower_id)
    result = await session.execute(stmt)
    open_defects = list(result.scalars().all())

    violations = []
    critical_unresolved = [d for d in open_defects if d.severity == "critical"]
    high_unresolved = [d for d in open_defects if d.severity == "high"]
    if critical_unresolved:
        violations.append(f"{len(critical_unresolved)} critical defect(s) unresolved without a resolution plan.")
    if high_unresolved:
        violations.append(f"{len(high_unresolved)} high-severity defect(s) pending review.")
    if not violations:
        violations = []

    risk_level = "critical" if critical_unresolved else ("high" if high_unresolved else "low")
    data = {
        "compliance_status": "non_compliant" if violations else "compliant",
        "overall_risk_level": risk_level,
        "violation_count": len(violations),
        "approval_count": 0,
        "violations": violations,
        "safety_alerts": [
            f"{len(critical_unresolved)} critical defect(s) require immediate maintenance intervention."
        ] if critical_unresolved else [],
        "required_approvals": [],
        "rules": COMPLIANCE_RULES,
        "summary": (
            "Compliance assessment complete: all rules satisfied."
            if not violations else f"Compliance assessment found {len(violations)} violation(s)."
        ),
    }
    return {"data": data}


async def _fleet_context(session: AsyncSession, tower_ids: list[UUID] | None) -> dict:
    service = ExecutiveService(session)
    summary = await service.get_dashboard_summary(source="report")
    ranking = await service.get_asset_ranking()
    if tower_ids:
        id_set = {str(t) for t in tower_ids}
        ranking = [r for r in ranking if str(r.tower_id) in id_set]

    data = {
        "tower_count": len(ranking),
        "avg_health": round(
            sum(r.health_score for r in ranking if r.health_score is not None) / max(len(ranking), 1), 1
        ),
        "avg_risk": round(
            sum(r.risk_score for r in ranking if r.risk_score is not None) / max(len(ranking), 1), 1
        ),
        "critical_count": sum(1 for r in ranking if r.risk_level in ("critical", "high")),
        "open_defects": sum(r.open_defects for r in ranking),
        "asset_ranking": [r.model_dump() for r in ranking],
        "risk_matrix": summary.risk_matrix.model_dump() if summary.risk_matrix else None,
        "trends": [s.model_dump() for s in summary.series.get("fleet_health_trend", [])],
        "summary": f"Fleet summary across {len(ranking)} assets.",
    }
    return {"data": data}


async def _executive_context(
    session: AsyncSession, date_from: date | None, date_to: date | None
) -> dict:
    service = ExecutiveService(session)
    summary = await service.get_dashboard_summary(source="report")
    context = {
        "kpis": [k.model_dump() for k in summary.kpis],
        "fleet": summary.fleet,
        "summary": (
            f"Fleet health is {summary.fleet.get('avg_health_score')}% with "
            f"{summary.fleet.get('critical')} critical asset(s) and "
            f"{summary.fleet.get('open_defects')} open defect(s)."
        ),
        "key_findings": [
            i["message"] for i in summary.insights
            if i["type"] in ("positive", "negative", "warning")
        ],
        "business_risks": [
            i["message"] for i in summary.insights
            if i["type"] in ("negative", "warning") and i.get("severity") in ("critical", "high", "medium")
        ],
        "maintenance_priorities": [
            i["message"] for i in summary.insights if i["type"] == "action"
        ],
        "recommended_actions": [
            f"{i['title']}: {i['message']}" for i in summary.insights[:5]
        ],
        "cost_optimizations": [],
        "analytics": None,
        "asset_ranking": [r.model_dump() for r in summary.asset_ranking[:10]],
    }
    if date_from or date_to:
        period = "daily"
        analytics = {
            dim: (await service.get_analytics(period, dim)).model_dump()
            for dim in ("missions", "inspections", "failures", "maintenance")
        }
        context["analytics"] = analytics
    return context
