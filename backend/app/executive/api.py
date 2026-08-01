"""Executive intelligence API — dashboard, analytics, copilot, reports, exports.

Mounted at /api/v1/executive. Provides:
- GET  /dashboard            — full executive dashboard snapshot
- GET  /analytics            — period analytics (daily..yearly, 4 dimensions)
- GET  /risk-matrix          — probability x impact risk matrix
- GET  /asset-ranking        — ranked assets with health/risk context
- GET  /insights             — deterministic executive insights
- POST /copilot/ask          — natural language Q&A via ADK executive copilot
- POST /reports/generate     — generate a report (background by default)
- GET  /reports/{id}/download?format=... — download a report in any format
- POST /exports              — start an async export job
- GET  /exports              — list export jobs
- GET  /exports/{id}         — export job status
- GET  /exports/{id}/download — download completed export
- CRUD /schedules            — scheduled report definitions
"""

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db_session
from app.executive.reports import (
    REPORT_TYPES,
    build_report_context,
    normalize_report_type,
    template_for,
    title_for,
)
from app.executive.schemas import (
    AnalyticsReport,
    CopilotResponse,
    DashboardSummary,
    ExportJob,
    ExportRequest,
    ReportGenerateRequest,
    ReportListResponse,
    ReportResponse,
    ScheduledReportCreate,
    ScheduledReportResponse,
)
from app.executive.service import ExecutiveService, normalize_dimension, normalize_period

router = APIRouter()


def _utcnow() -> datetime:
    return datetime.now(UTC)


@router.get("/dashboard", response_model=DashboardSummary)
async def executive_dashboard(db: AsyncSession = Depends(get_db_session)) -> DashboardSummary:
    """Full executive dashboard snapshot: KPIs, trends, risk matrix, ranking."""
    service = ExecutiveService(db)
    return await service.get_dashboard_summary()


@router.get("/analytics", response_model=AnalyticsReport)
async def executive_analytics(
    period: str = Query("monthly", description="daily|weekly|monthly|quarterly|yearly"),
    dimension: str = Query("missions", description="missions|inspections|failures|maintenance"),
    db: AsyncSession = Depends(get_db_session),
) -> AnalyticsReport:
    """Aggregated analytics for a period and dimension."""
    return await ExecutiveService(db).get_analytics(
        normalize_period(period), normalize_dimension(dimension)
    )


@router.get("/risk-matrix")
async def risk_matrix(db: AsyncSession = Depends(get_db_session)) -> dict:
    """Probability x impact risk matrix across the fleet."""
    matrix = await ExecutiveService(db).get_risk_matrix()
    return matrix.model_dump()


@router.get("/asset-ranking")
async def asset_ranking(db: AsyncSession = Depends(get_db_session)) -> dict:
    """All assets ranked by health with risk and maintenance context."""
    rows = await ExecutiveService(db).get_asset_ranking()
    return {"items": [r.model_dump() for r in rows], "total": len(rows)}


@router.get("/insights")
async def executive_insights(db: AsyncSession = Depends(get_db_session)) -> dict:
    """Deterministic executive insights from current fleet state."""
    summary = await ExecutiveService(db).get_dashboard_summary(source="insights")
    return {"insights": summary.insights, "generated_at": summary.generated_at}


@router.post("/copilot/ask", response_model=CopilotResponse)
async def copilot_ask(payload: dict, db: AsyncSession = Depends(get_db_session)) -> CopilotResponse:
    """Natural language Q&A against fleet intelligence.

    Delegates to the ADK executive copilot agent when available; falls
    back to a deterministic rule-based answer so the API always responds.
    """
    question = (payload.get("question") or "").strip() or "Provide an executive summary"
    period = normalize_period(payload.get("period", "monthly"))
    service = ExecutiveService(db)
    context = await service.build_copilot_context(period)

    try:
        from app.agents.copilot.invoke import ask_executive_copilot
        result = await ask_executive_copilot(question, context)
        if result:
            return CopilotResponse(**result, question=question)
    except Exception:
        pass

    return _fallback_copilot(question, context)


def _fallback_copilot(question: str, context: dict) -> CopilotResponse:
    """Deterministic fallback answer built from dashboard context."""
    dashboard = context.get("dashboard", {})
    fleet = dashboard.get("fleet", {})
    kpis = {k.get("key"): k for k in dashboard.get("kpis", [])}

    fleet_health = fleet.get("avg_health_score")
    critical = fleet.get("critical", 0)
    open_defects = fleet.get("open_defects", 0)
    mission_success = kpis.get("mission_success", {}).get("value")

    findings = [
        f"Fleet health is {fleet_health}% with {fleet.get('active_towers', 0)} active assets."
    ]
    risks = [
        f"{critical} asset(s) flagged as critical and require immediate attention."
    ] if critical else ["No critical assets currently flagged."]
    if open_defects:
        risks.append(f"{open_defects} open defect(s) remain unresolved.")
    priorities = [
        i["message"] for i in dashboard.get("insights", []) if i.get("type") == "action"
    ] or ["No urgent maintenance actions at this time."]
    actions = [
        "Continue scheduled inspection cadence for all active assets.",
        "Monitor degraded assets until health recovers above 60.",
    ]

    lowered = question.lower()
    if any(word in lowered for word in ("risk", "critical")):
        summary = f"Risk assessment: {len(risks)} key risk(s) identified; average risk score {fleet.get('risk_score')}."
    elif any(word in lowered for word in ("maintenance", "backlog")):
        summary = f"Maintenance overview: {len(priorities)} prioritized action(s) from the current backlog."
    elif any(word in lowered for word in ("mission", "success")):
        summary = f"Mission performance: success rate {mission_success}% across {fleet.get('total_missions', 0)} missions."
    elif any(word in lowered for word in ("cost", "spend", "budget")):
        summary = "Cost optimization: prioritize critical defects to avoid failure-driven emergency repairs."
    else:
        summary = (
            f"Executive summary: fleet health {fleet_health}%, {critical} critical asset(s), "
            f"{open_defects} open defect(s). Overall posture is "
            + ("healthy" if (fleet_health or 0) >= 75 else "watchful") + "."
        )

    return CopilotResponse(
        question=question,
        summary=summary,
        key_findings=findings,
        business_risks=risks,
        maintenance_priorities=priorities,
        cost_optimizations=[
            "Repair critical defects first to prevent emergency maintenance premiums."
        ],
        recommended_actions=actions,
    )


# ── Report generation ─────────────────────────────────────────────────

@router.post("/reports/generate", response_model=ReportResponse)
async def generate_report(
    request: ReportGenerateRequest,
    db: AsyncSession = Depends(get_db_session),
) -> ReportResponse:
    """Generate a report synchronously (small data sets) and persist it.

    For large/fleet reports prefer background=True (default) which
    delegates to Celery via the /api/v1/reports/generate route.
    """
    from app.repositories import ReportRepository

    report_type = normalize_report_type(request.report_type)
    if report_type not in REPORT_TYPES:
        raise HTTPException(status_code=422, detail=f"Unsupported report type '{report_type}'")

    if request.background:
        raise HTTPException(status_code=202, detail="Use POST /api/v1/reports/generate for background generation")

    report_id = uuid.uuid4()
    context = await build_report_context(
        db, report_type,
        tower_id=request.tower_id,
        tower_ids=request.tower_ids,
        date_from=request.date_from,
        date_to=request.date_to,
        report_id=str(report_id),
    )

    try:
        from app.executive.exporter import export_bytes
        template_name = template_for(report_type)
        fmt = request.format or "pdf"
        file_bytes, _ = export_bytes(context, fmt, template_name=template_name)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Export generation failed: {exc}") from exc

    from app.executive.exporter import save_export
    path = save_export(file_bytes, fmt, str(report_id))

    repo = ReportRepository(db)
    report = await repo.create(
        tower_id=request.tower_id,
        type=report_type,
        title=request.title or title_for(report_type, request.date_from, request.date_to),
        gcs_path=path,
        file_size_bytes=len(file_bytes),
        page_count=None,
        generated_by_agent="executive_service",
        report_metadata={"format": fmt, **context.get("data", {})},
        date_from=request.date_from,
        date_to=request.date_to,
        generated_at=_utcnow(),
    )
    await db.commit()
    await db.refresh(report)
    return ReportResponse.model_validate(report)


@router.get("/reports", response_model=ReportListResponse)
async def list_reports(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    report_type: str | None = Query(None, alias="type"),
    tower_id: uuid.UUID | None = None,
    db: AsyncSession = Depends(get_db_session),
) -> ReportListResponse:
    """Paginated report history, optionally filtered by type or tower."""
    from app.repositories import ReportRepository

    repo = ReportRepository(db)
    filters = {}
    if report_type:
        filters["type"] = report_type
    if tower_id:
        filters["tower_id"] = tower_id

    items, total = await repo.list(
        offset=(page - 1) * size, limit=size, order_by="generated_at", **filters
    )
    pages = max(1, -(-total // size)) if total else 1
    return ReportListResponse(
        items=[ReportResponse.model_validate(r) for r in items],
        total=total, page=page, size=size, pages=pages,
    )


@router.get("/reports/{report_id}/download")
async def download_report(
    report_id: uuid.UUID,
    format: str = Query("pdf", description="pdf|xlsx|csv|json"),
    db: AsyncSession = Depends(get_db_session),
) -> dict:
    """Return a download URL/path for an existing report.

    The actual file stream is served by GET /api/v1/reports/{id}/download
    which handles the original format automatically.
    """
    from app.repositories import ReportRepository
    repo = ReportRepository(db)
    report = await repo.get(report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")
    return {
        "report_id": str(report.id),
        "format": format,
        "url": f"/api/v1/reports/{report.id}/download?format={format}",
        "gcs_path": report.gcs_path,
    }


# ── Async export jobs ─────────────────────────────────────────────────

@router.post("/exports", response_model=ExportJob)
async def start_export(request: ExportRequest, db: AsyncSession = Depends(get_db_session)) -> ExportJob:
    """Start a background export job (pdf|xlsx|csv|json)."""
    from app.repositories import ReportExportRepository

    fmt = (request.format or "xlsx").lower()
    if fmt not in ("pdf", "xlsx", "csv", "json"):
        raise HTTPException(status_code=422, detail=f"Unsupported format '{fmt}'")

    repo = ReportExportRepository(db)
    job = await repo.create(
        report_type=normalize_report_type(request.report_type),
        format=fmt,
        status="pending",
        tower_ids=[str(t) for t in request.tower_ids] if request.tower_ids else None,
    )
    await db.commit()
    await db.refresh(job)

    try:
        from app.workers.tasks.report_tasks import task_export_report
        task_export_report.delay(
            str(job.id), job.report_type, job.format,
            [str(t) for t in (request.tower_ids or [])],
            request.date_from.isoformat() if request.date_from else None,
            request.date_to.isoformat() if request.date_to else None,
        )
    except Exception:
        pass

    return ExportJob.model_validate(job)


@router.get("/exports", response_model=list[ExportJob])
async def list_exports(
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db_session),
) -> list[ExportJob]:
    """Recent export jobs, newest first."""
    from app.repositories import ReportExportRepository

    repo = ReportExportRepository(db)
    items, _ = await repo.list(limit=limit, order_by="created_at")
    return [ExportJob.model_validate(j) for j in items]


@router.get("/exports/{export_id}", response_model=ExportJob)
async def export_status(export_id: uuid.UUID, db: AsyncSession = Depends(get_db_session)) -> ExportJob:
    """Status of a single export job."""
    from app.repositories import ReportExportRepository
    repo = ReportExportRepository(db)
    job = await repo.get(export_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Export job not found")
    return ExportJob.model_validate(job)


@router.get("/exports/{export_id}/download")
async def download_export(export_id: uuid.UUID, db: AsyncSession = Depends(get_db_session)) -> dict:
    """Return download details for a completed export job."""
    from app.repositories import ReportExportRepository
    repo = ReportExportRepository(db)
    job = await repo.get(export_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Export job not found")
    if job.status != "completed" or not job.file_path:
        raise HTTPException(status_code=409, detail=f"Export not ready (status: {job.status})")
    return {
        "export_id": str(job.id),
        "format": job.format,
        "url": f"/api/v1/executive/exports/{job.id}/download-file",
        "file_path": job.file_path,
        "file_size_bytes": job.file_size_bytes,
    }


@router.get("/exports/{export_id}/download-file")
async def download_export_file(export_id: uuid.UUID, db: AsyncSession = Depends(get_db_session)):
    """Stream the completed export file bytes."""
    from fastapi.responses import Response

    from app.executive.exporter import CONTENT_TYPES, load_export
    from app.repositories import ReportExportRepository

    repo = ReportExportRepository(db)
    job = await repo.get(export_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Export job not found")
    if job.status != "completed" or not job.file_path:
        raise HTTPException(status_code=409, detail=f"Export not ready (status: {job.status})")

    file_bytes = load_export(job.file_path)
    if file_bytes is None:
        raise HTTPException(status_code=404, detail="Export file not found on disk")
    filename = f"aerotwin_{job.report_type}_{str(job.id)[:8]}.{job.format}"
    return Response(
        content=file_bytes,
        media_type=CONTENT_TYPES.get(job.format, "application/octet-stream"),
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ── Scheduled reports ─────────────────────────────────────────────────

@router.post("/schedules", response_model=ScheduledReportResponse)
async def create_schedule(
    request: ScheduledReportCreate,
    db: AsyncSession = Depends(get_db_session),
) -> ScheduledReportResponse:
    """Create a recurring report schedule."""
    from app.repositories import ScheduledReportRepository
    from app.services.schedule_planner import compute_next_run

    repo = ScheduledReportRepository(db)
    schedule = await repo.create(
        name=request.name,
        report_type=normalize_report_type(request.report_type),
        cadence=request.cadence,
        format=(request.format or "pdf").lower(),
        tower_ids=[str(t) for t in request.tower_ids] if request.tower_ids else None,
        recipients=request.recipients or None,
        enabled=request.enabled,
        next_run_at=compute_next_run(request.cadence),
    )
    await db.commit()
    await db.refresh(schedule)
    return ScheduledReportResponse.model_validate(schedule)


@router.get("/schedules", response_model=list[ScheduledReportResponse])
async def list_schedules(db: AsyncSession = Depends(get_db_session)) -> list[ScheduledReportResponse]:
    """All scheduled report definitions."""
    from app.repositories import ScheduledReportRepository
    repo = ScheduledReportRepository(db)
    items, _ = await repo.list(limit=100, order_by="created_at")
    return [ScheduledReportResponse.model_validate(s) for s in items]


@router.delete("/schedules/{schedule_id}")
async def delete_schedule(schedule_id: uuid.UUID, db: AsyncSession = Depends(get_db_session)) -> dict:
    """Delete a scheduled report definition."""
    from app.repositories import ScheduledReportRepository
    repo = ScheduledReportRepository(db)
    deleted = await repo.delete(schedule_id, soft=False)
    if not deleted:
        raise HTTPException(status_code=404, detail="Schedule not found")
    await db.commit()
    return {"status": "deleted", "schedule_id": str(schedule_id)}
