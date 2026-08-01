"""Executive agent tools — live fleet intelligence for ADK agents.

Sync wrappers over the async executive service so agents get real,
database-backed KPIs, analytics, risk, and ranking data instead of stubs.
Each call uses its own short-lived DB session.
"""

import asyncio
import uuid
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from app.executive.service import ExecutiveService, normalize_dimension, normalize_period


def _service_run(coro_factory) -> Any:
    """Run an async executive service call with a fresh DB session."""

    async def _do() -> Any:
        from app.database import async_session_factory

        session = await async_session_factory()
        async with session:
            return await coro_factory(session)

    return asyncio.run(_do())


def get_executive_dashboard() -> dict:
    """Return the full executive dashboard snapshot: KPIs, trends, risk matrix, asset ranking.

    Returns:
        dict with kpis, fleet summary, series, risk_matrix, asset_ranking, insights.
    """
    return _service_run(
        lambda s: ExecutiveService(s).get_dashboard_summary()
    ).model_dump()


def get_fleet_analytics(period: str = "monthly", dimension: str = "missions") -> dict:
    """Return aggregated analytics for a time period and metric dimension.

    Args:
        period: One of daily|weekly|monthly|quarterly|yearly.
        dimension: One of missions|inspections|failures|maintenance.

    Returns:
        dict with period, dimension, total, buckets, trend, change vs previous period.
    """
    return _service_run(
        lambda s: ExecutiveService(s).get_analytics(
            normalize_period(period), normalize_dimension(dimension)
        )
    ).model_dump()


def get_risk_matrix() -> dict:
    """Return the fleet probability x impact risk matrix.

    Returns:
        dict with grid of risk cells, counts, and average risk score.
    """
    return _service_run(
        lambda s: ExecutiveService(s).get_risk_matrix()
    ).model_dump()


def get_asset_ranking() -> dict:
    """Return all assets ranked by health with risk and maintenance context.

    Returns:
        dict with items list (tower id, health score, risk level, open defects).
    """
    rows = _service_run(
        lambda s: ExecutiveService(s).get_asset_ranking()
    )
    return {"items": [r.model_dump() for r in rows], "total": len(rows)}


def get_executive_insights() -> dict:
    """Return deterministic executive insights from the current fleet state.

    Returns:
        dict with insights list (type, severity, title, message, metric, trend).
    """
    summary = _service_run(
        lambda s: ExecutiveService(s).get_dashboard_summary(source="agent_tool")
    )
    return {"insights": summary.insights, "generated_at": summary.generated_at}


def generate_report_export(
    report_type: str = "executive",
    format: str = "xlsx",
    tower_id: str | None = None,
) -> dict:
    """Generate a report file synchronously and save it to local storage.

    Args:
        report_type: inspection|mission|maintenance|executive|compliance|fleet.
        format: pdf|xlsx|csv|json.
        tower_id: Optional tower UUID string to scope the report.

    Returns:
        dict with status, file path, size, and format.
    """
    try:
        from app.executive.exporter import export_bytes, save_export
        from app.executive.reports import build_report_context, template_for

        fmt = (format or "xlsx").lower()

        async def _generate() -> str:
            from app.database import async_session_factory

            session = await async_session_factory()
            async with session:
                context = await build_report_context(
                    session, report_type,
                    tower_id=UUID(tower_id) if tower_id else None,
                )
                file_bytes, _ = export_bytes(
                    context, fmt, template_name=template_for(report_type)
                )
                return save_export(file_bytes, fmt, str(uuid.uuid4()))

        path = asyncio.run(_generate())
        return {
            "status": "success",
            "report_type": report_type,
            "format": fmt,
            "file_path": path,
            "generated_at": datetime.now(UTC).isoformat(),
        }
    except Exception as exc:
        return {"status": "error", "error": str(exc)}


def create_scheduled_report(
    name: str,
    report_type: str = "executive",
    cadence: str = "weekly",
    format: str = "pdf",
    tower_ids: list[str] | None = None,
) -> dict:
    """Create a recurring report schedule.

    Args:
        name: Human-readable schedule name.
        report_type: inspection|mission|maintenance|executive|compliance|fleet.
        cadence: daily|weekly|monthly|quarterly|yearly.
        format: pdf|xlsx|csv|json.
        tower_ids: Optional tower UUID strings to scope fleet reports.

    Returns:
        dict with schedule id, cadence, and next run time.
    """
    try:
        from app.executive.reports import normalize_report_type
        from app.repositories import ScheduledReportRepository
        from app.services.schedule_planner import compute_next_run

        async def _create() -> dict:
            from app.database import async_session_factory

            session = await async_session_factory()
            async with session:
                repo = ScheduledReportRepository(session)
                schedule = await repo.create(
                    name=name,
                    report_type=normalize_report_type(report_type),
                    cadence=cadence,
                    format=(format or "pdf").lower(),
                    tower_ids=tower_ids or None,
                    recipients=None,
                    enabled=True,
                    next_run_at=compute_next_run(cadence),
                )
                await session.commit()
                await session.refresh(schedule)
                return {
                    "schedule_id": str(schedule.id),
                    "name": schedule.name,
                    "report_type": schedule.report_type,
                    "cadence": schedule.cadence,
                    "format": schedule.format,
                    "next_run_at": schedule.next_run_at.isoformat(),
                }

        return {"status": "success", **asyncio.run(_create())}
    except Exception as exc:
        return {"status": "error", "error": str(exc)}


def list_generated_reports(limit: int = 10) -> dict:
    """List the most recently generated report records.

    Args:
        limit: Maximum number of reports to return (default 10).

    Returns:
        dict with reports list (id, type, title, size, generated_at).
    """
    try:
        from app.repositories import ReportRepository

        async def _list() -> list[dict]:
            from app.database import async_session_factory

            session = await async_session_factory()
            async with session:
                items, total = await ReportRepository(session).list(
                    limit=limit, order_by="generated_at"
                )
                return [
                    {
                        "id": str(r.id),
                        "type": r.type,
                        "title": r.title,
                        "file_size_bytes": r.file_size_bytes,
                        "generated_at": (
                            r.generated_at.isoformat() if r.generated_at else None
                        ),
                    }
                    for r in items
                ]

        items = asyncio.run(_list())
        return {"status": "success", "total": len(items), "reports": items}
    except Exception as exc:
        return {"status": "error", "error": str(exc)}
