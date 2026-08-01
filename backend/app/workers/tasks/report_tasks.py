"""
AeroTwin AI — Report Generation Celery Tasks

Background tasks for generating PDF/XLSX/CSV/JSON reports using Jinja2
templating (PDF via WeasyPrint) and the executive data assembly layer.

Tasks:
- task_generate_report: Generate a single tower report
- task_generate_fleet_report: Generate a fleet-wide aggregate report
- task_generate_executive_summary: Generate a period-based executive summary
- task_export_report: Async export job (pdf|xlsx|csv|json)
- task_process_scheduled_reports: Process due recurring report schedules
"""

import asyncio
import time
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any
from uuid import UUID

import structlog

from app.workers.celery_app import celery_app

logger = structlog.get_logger(__name__)

# Prefer the executive template pack; fall back to the legacy path.
_LEGACY_TEMPLATES = Path("app/workers/tasks/templates")


def _render_pdf(template_name: str, context: dict) -> tuple[bytes, int]:
    """Render a Jinja2 template to a PDF byte string using WeasyPrint.

    Args:
        template_name: Name of the Jinja2 template file.
        context: Template variable context dict.

    Returns:
        Tuple of (pdf_bytes, page_count).
    """
    from app.executive.exporter import TEMPLATES_DIR, generate_pdf

    # If the template lives in the legacy workers directory, use it there.
    if (Path(__file__).parent / "templates" / template_name).exists() and \
            not (TEMPLATES_DIR / template_name).exists():
        import jinja2
        from weasyprint import HTML

        loader = jinja2.FileSystemLoader(
            searchpath=str(Path(__file__).parent / "templates")
        )
        env = jinja2.Environment(loader=loader)
        html_content = env.get_template(template_name).render(**context)
        pdf_bytes = HTML(string=html_content).write_pdf()
        return pdf_bytes, _estimate_page_count(pdf_bytes)

    return generate_pdf(template_name, context)


def _estimate_page_count(pdf_bytes: bytes) -> int:
    """Estimate page count from raw PDF bytes by counting page objects."""
    try:
        return pdf_bytes.count(b"/Type /Page") - pdf_bytes.count(b"/Type /Pages")
    except Exception:
        return 1


async def _store_report(
    tower_id: str,
    report_type: str,
    report_id: str,
    pdf_bytes: bytes,
) -> dict:
    """Store the generated PDF to the configured storage backend.

    Args:
        tower_id: Tower identifier for the report.
        report_type: Type of report (inspection, fleet, executive).
        report_id: Unique report identifier.
        pdf_bytes: Generated PDF content.

    Returns:
        Dict with storage path and metadata.
    """


    from app.config import get_settings

    settings = get_settings()
    gcs_path = f"reports/{report_type}/{report_id}.pdf"

    try:
        from google.cloud import storage

        client = storage.Client()
        bucket = client.bucket(settings.gcs_reports_bucket)
        blob = bucket.blob(gcs_path)
        blob.upload_from_string(pdf_bytes, content_type="application/pdf")
        stored_path = f"gs://{settings.gcs_reports_bucket}/{gcs_path}"
    except Exception:
        local_dir = Path("data/reports")
        local_dir.mkdir(parents=True, exist_ok=True)
        local_path = local_dir / f"{report_id}.pdf"
        local_path.write_bytes(pdf_bytes)
        stored_path = str(local_path)

    return {
        "gcs_path": stored_path,
        "file_size_bytes": len(pdf_bytes),
    }


def _async_run(coro) -> Any:
    """Run an async coroutine synchronously (Celery task bodies are sync)."""
    return asyncio.run(coro)


def _session_factory():
    from app.database import async_session_factory
    return async_session_factory()


def _build_context(*args, **kwargs) -> dict:
    """Build a report context using its own short-lived DB session."""
    from app.executive.reports import build_report_context

    async def _do() -> dict:
        async with _session_factory() as session:
            return await build_report_context(session, *args, **kwargs)

    return _async_run(_do())


@celery_app.task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    acks_late=True,
    queue="reports",
)
def task_generate_report(
    self,
    report_id: str,
    tower_id: str,
    report_type: str,
    template_data: dict[str, Any] | None = None,
) -> dict:
    """Generate a PDF report for a single tower.

    Args:
        report_id: Unique report identifier.
        tower_id: The tower this report covers.
        report_type: Type of report (inspection, health, maintenance).
        template_data: Optional context data for the Jinja2 template.

    Returns:
        Dict with report metadata, storage path, and generation stats.
    """
    t0 = time.monotonic()
    logger.info(
        "Generating report",
        report_id=report_id,
        tower_id=tower_id,
        report_type=report_type,
    )

    try:
        from app.executive.reports import template_for

        context = _build_context(
            report_type,
            tower_id=UUID(tower_id) if tower_id else None,
            report_id=report_id,
        )
        if template_data:
            context["data"] = {**(context.get("data") or {}), **template_data}

        template_name = template_for(report_type)
        pdf_bytes, page_count = _render_pdf(template_name, context)

        storage_result = _async_run(
            _store_report(tower_id or "tower", report_type, report_id, pdf_bytes)
        )
        elapsed = time.monotonic() - t0

        _persist_report(
            report_id, tower_id, report_type, pdf_bytes,
            storage_result["gcs_path"], page_count,
        )

        logger.info(
            "Report generated",
            report_id=report_id,
            pages=page_count,
            size_bytes=storage_result["file_size_bytes"],
            elapsed_seconds=round(elapsed, 2),
        )

        return {
            "report_id": report_id,
            "tower_id": tower_id,
            "report_type": report_type,
            "page_count": page_count,
            "file_size_bytes": storage_result["file_size_bytes"],
            "gcs_path": storage_result["gcs_path"],
            "generated_at": datetime.now(UTC).isoformat(),
            "elapsed_seconds": round(elapsed, 2),
            "status": "completed",
        }

    except Exception as exc:
        logger.exception("Report generation failed", report_id=report_id)
        raise self.retry(exc=exc)


def _session_factory():
    from app.database import async_session_factory
    return async_session_factory()


def _persist_report(
    report_id: str,
    tower_id: str | None,
    report_type: str,
    file_bytes: bytes,
    stored_path: str,
    page_count: int | None,
    title: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    metadata: dict | None = None,
) -> None:
    """Persist a report record after successful generation."""
    try:
        from sqlalchemy import select

        from app.executive.reports import title_for
        from app.models.report import Report

        async def _do() -> None:
            async with _session_factory() as session:
                exists = await session.execute(
                    select(Report).where(Report.id == UUID(report_id))
                )
                if exists.scalar_one_or_none() is not None:
                    return
                session.add(Report(
                    id=UUID(report_id),
                    tower_id=UUID(tower_id) if tower_id else None,
                    type=report_type,
                    title=title or title_for(report_type, date_from, date_to),
                    gcs_path=stored_path,
                    file_size_bytes=len(file_bytes),
                    page_count=page_count,
                    generated_by_agent="executive_service",
                    report_metadata=metadata,
                    date_from=date_from,
                    date_to=date_to,
                    generated_at=datetime.now(UTC),
                ))
                await session.commit()

        _async_run(_do())
    except Exception:
        logger.warning("Could not persist report record", exc_info=True)


@celery_app.task(
    bind=True,
    max_retries=2,
    default_retry_delay=120,
    queue="reports",
)
def task_generate_fleet_report(
    self,
    report_type: str,
    tower_ids: list[str],
) -> dict:
    """Generate a fleet-wide aggregate report covering multiple towers.

    Args:
        report_type: Type of fleet report (health_summary, risk_overview, fleet).
        tower_ids: List of tower identifiers to include.

    Returns:
        Dict with aggregated report metadata and fleet statistics.
    """
    t0 = time.monotonic()
    logger.info("Generating fleet report", report_type=report_type, tower_count=len(tower_ids))

    try:
        import uuid

        report_id = str(uuid.uuid4())

        uuids = [UUID(t) for t in tower_ids if t]
        context = _build_context(
            "fleet",
            tower_ids=uuids,
            report_id=report_id,
        )

        # Legacy template names (fleet_health_summary.html etc.) map to fleet_report.html
        template_name = (
            "fleet_report.html"
            if report_type in ("fleet", "health_summary", "risk_overview")
            else f"fleet_{report_type}.html"
        )
        pdf_bytes, page_count = _render_pdf(template_name, context)

        storage_result = _async_run(
            _store_report("fleet", report_type, report_id, pdf_bytes)
        )
        elapsed = time.monotonic() - t0

        _persist_report(report_id, None, "fleet", pdf_bytes, storage_result["gcs_path"], page_count)

        logger.info(
            "Fleet report generated",
            report_id=report_id,
            tower_count=len(tower_ids),
            pages=page_count,
            elapsed_seconds=round(elapsed, 2),
        )

        return {
            "report_id": report_id,
            "report_type": report_type,
            "tower_count": len(tower_ids),
            "page_count": page_count,
            "file_size_bytes": storage_result["file_size_bytes"],
            "gcs_path": storage_result["gcs_path"],
            "generated_at": datetime.now(UTC).isoformat(),
            "elapsed_seconds": round(elapsed, 2),
            "status": "completed",
        }

    except Exception as exc:
        logger.exception("Fleet report generation failed")
        raise self.retry(exc=exc)


@celery_app.task(
    bind=True,
    max_retries=2,
    default_retry_delay=120,
    queue="reports",
)
def task_generate_executive_summary(
    self,
    period_start: str,
    period_end: str,
) -> dict:
    """Generate an executive summary report for a given time period.

    Args:
        period_start: ISO format start date of the reporting period.
        period_end: ISO format end date of the reporting period.

    Returns:
        Dict with summary report metadata and period statistics.
    """
    t0 = time.monotonic()
    logger.info("Generating executive summary", period_start=period_start, period_end=period_end)

    try:
        import uuid

        report_id = str(uuid.uuid4())

        start_date = date.fromisoformat(period_start) if period_start else None
        end_date = date.fromisoformat(period_end) if period_end else None
        context = _build_context(
            "executive",
            date_from=start_date,
            date_to=end_date,
            report_id=report_id,
        )

        template_name = "executive_summary.html"
        pdf_bytes, page_count = _render_pdf(template_name, context)

        storage_result = _async_run(
            _store_report("executive", "executive_summary", report_id, pdf_bytes)
        )
        elapsed = time.monotonic() - t0

        _persist_report(
            report_id, None, "executive", pdf_bytes, storage_result["gcs_path"],
            page_count, date_from=start_date, date_to=end_date,
        )

        logger.info(
            "Executive summary generated",
            report_id=report_id,
            pages=page_count,
            elapsed_seconds=round(elapsed, 2),
        )

        return {
            "report_id": report_id,
            "period_start": period_start,
            "period_end": period_end,
            "page_count": page_count,
            "file_size_bytes": storage_result["file_size_bytes"],
            "gcs_path": storage_result["gcs_path"],
            "generated_at": datetime.now(UTC).isoformat(),
            "elapsed_seconds": round(elapsed, 2),
            "status": "completed",
        }

    except Exception as exc:
        logger.exception("Executive summary generation failed")
        raise self.retry(exc=exc)


@celery_app.task(
    bind=True,
    max_retries=2,
    default_retry_delay=60,
    acks_late=True,
    queue="reports",
)
def task_export_report(
    self,
    export_id: str,
    report_type: str,
    fmt: str,
    tower_ids: list[str] | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
) -> dict:
    """Run an async export job and update its status.

    Args:
        export_id: ReportExport record id.
        report_type: Report type for the export.
        fmt: Export format (pdf|xlsx|csv|json).
        tower_ids: Optional towers to scope fleet exports.
        date_from: ISO date for the report period.
        date_to: ISO date for the report period.

    Returns:
        Dict with export job result metadata.
    """
    t0 = time.monotonic()
    logger.info("Running export job", export_id=export_id, fmt=fmt, report_type=report_type)

    try:
        from app.executive.exporter import (
            export_bytes,
            save_export,
            template_for,
        )

        uuids = [UUID(t) for t in (tower_ids or [])]
        start_date = date.fromisoformat(date_from) if date_from else None
        end_date = date.fromisoformat(date_to) if date_to else None

        context = _build_context(
            report_type,
            tower_ids=uuids,
            date_from=start_date,
            date_to=end_date,
        )

        file_bytes, _ = export_bytes(
            context, fmt, template_name=template_for(report_type)
        )
        path = save_export(file_bytes, fmt, export_id)
        elapsed = time.monotonic() - t0

        _finalize_export(export_id, path, len(file_bytes), error=None)

        return {
            "export_id": export_id,
            "format": fmt,
            "report_type": report_type,
            "file_path": path,
            "file_size_bytes": len(file_bytes),
            "elapsed_seconds": round(elapsed, 2),
            "status": "completed",
        }

    except Exception as exc:
        logger.exception("Export job failed", export_id=export_id)
        _finalize_export(export_id, None, None, error=str(exc))
        raise self.retry(exc=exc)


def _finalize_export(
    export_id: str,
    file_path: str | None,
    file_size_bytes: int | None,
    error: str | None,
) -> None:
    """Update the ReportExport record with the job outcome."""
    try:
        from datetime import datetime

        from sqlalchemy import select

        from app.models.executive import ReportExport

        async def _do() -> None:
            async with _session_factory() as session:
                result = await session.execute(
                    select(ReportExport).where(ReportExport.id == UUID(export_id))
                )
                job = result.scalar_one_or_none()
                if job is None:
                    return
                job.status = "failed" if error else "completed"
                job.file_path = file_path
                job.file_size_bytes = file_size_bytes
                job.error = error
                job.completed_at = datetime.now(UTC)
                await session.commit()

        _async_run(_do())
    except Exception:
        logger.warning("Could not finalize export job", exc_info=True)


@celery_app.task(
    bind=True,
    max_retries=1,
    default_retry_delay=300,
    queue="reports",
)
def task_process_scheduled_reports(self) -> dict:
    """Process all due scheduled report definitions.

    Runs on a beat schedule (every 15 minutes). For each due schedule,
    generates the report in the requested format and advances next_run_at.
    """
    t0 = time.monotonic()
    logger.info("Processing scheduled reports")
    processed: list[str] = []

    try:
        from datetime import datetime

        from sqlalchemy import select

        from app.executive.exporter import export_bytes, save_export, template_for
        from app.executive.reports import build_report_context
        from app.models.executive import ScheduledReport
        from app.services.schedule_planner import compute_next_run

        now = datetime.now(UTC)

        async def _do() -> list[str]:
            async with _session_factory() as session:
                result = await session.execute(
                    select(ScheduledReport)
                    .where(ScheduledReport.enabled.is_(True))
                    .where(ScheduledReport.next_run_at <= now)
                    .order_by(ScheduledReport.next_run_at.asc())
                    .limit(20)
                )
                schedules = list(result.scalars().all())
                for schedule in schedules:
                    try:
                        uuids = [UUID(t) for t in (schedule.tower_ids or [])]
                        context = await build_report_context(
                            session,
                            schedule.report_type,
                            tower_ids=uuids,
                            report_id=str(schedule.id),
                        )
                        file_bytes, _ = export_bytes(
                            context,
                            schedule.format or "pdf",
                            template_name=template_for(schedule.report_type),
                        )
                        path = save_export(
                            file_bytes, schedule.format or "pdf", str(schedule.id),
                            subdir="scheduled",
                        )
                        schedule.last_run_at = now
                        schedule.next_run_at = compute_next_run(schedule.cadence)
                        schedule.last_result = {
                            "status": "completed",
                            "file_path": path,
                            "file_size_bytes": len(file_bytes),
                        }
                        schedule.error = None
                        processed.append(str(schedule.id))
                    except Exception as exc:
                        schedule.error = str(exc)
                        schedule.last_result = {"status": "failed", "error": str(exc)}
                await session.commit()
                return processed

        processed = _async_run(_do())
        elapsed = time.monotonic() - t0
        logger.info(
            "Scheduled reports processed",
            count=len(processed),
            elapsed_seconds=round(elapsed, 2),
        )
        return {
            "status": "completed",
            "processed": processed,
            "count": len(processed),
            "elapsed_seconds": round(elapsed, 2),
        }

    except Exception as exc:
        logger.exception("Scheduled report processing failed")
        raise self.retry(exc=exc)
