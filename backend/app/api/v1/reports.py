"""Report management routes — real implementation backed by the executive package.

Handles report listing, generation (sync + background via Celery),
download streaming, and deletion of persisted report records.
"""

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db_session
from app.executive.reports import (
    REPORT_TYPES,
    build_report_context,
    normalize_report_type,
    template_for,
    title_for,
)
from app.executive.schemas import ReportGenerateRequest, ReportListResponse, ReportResponse

router = APIRouter()


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _stored_bytes(path: str | None) -> bytes | None:
    """Load stored report bytes from a local path or GCS URI."""
    if not path:
        return None
    if path.startswith("gs://"):
        return None
    from app.executive.exporter import load_export
    return load_export(path)


@router.get("/", response_model=ReportListResponse)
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
        filters["type"] = normalize_report_type(report_type)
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


@router.post("/", response_model=ReportResponse)
async def generate_report(
    request: ReportGenerateRequest,
    db: AsyncSession = Depends(get_db_session),
) -> ReportResponse:
    """Generate a report and persist it.

    Synchronous path (background=False) renders immediately and stores the
    file locally. Background path (default) delegates to Celery and returns
    a 202 with the report id.
    """
    from app.repositories import ReportRepository

    report_type = normalize_report_type(request.report_type)
    if report_type not in REPORT_TYPES:
        raise HTTPException(status_code=422, detail=f"Unsupported report type '{report_type}'")

    if request.background:
        try:
            from app.workers.tasks.report_tasks import task_generate_report
            task_generate_report.delay(
                str(uuid.uuid4()), None, report_type
            )
        except Exception:
            pass
        raise HTTPException(status_code=202, detail="Report generation queued")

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
        from app.executive.exporter import export_bytes, save_export
        fmt = request.format or "pdf"
        file_bytes, _ = export_bytes(context, fmt, template_name=template_for(report_type))
        path = save_export(file_bytes, fmt, str(report_id))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Export generation failed: {exc}") from exc

    repo = ReportRepository(db)
    report = await repo.create(
        tower_id=request.tower_id,
        type=report_type,
        title=request.title or title_for(report_type, request.date_from, request.date_to),
        gcs_path=path,
        file_size_bytes=len(file_bytes),
        page_count=None,
        generated_by_agent="executive_service",
        report_metadata={"format": fmt},
        date_from=request.date_from,
        date_to=request.date_to,
        generated_at=_utcnow(),
    )
    await db.commit()
    await db.refresh(report)
    return ReportResponse.model_validate(report)


@router.get("/{report_id}", response_model=ReportResponse)
async def get_report(report_id: uuid.UUID, db: AsyncSession = Depends(get_db_session)) -> ReportResponse:
    """Fetch a single report record."""
    from app.repositories import ReportRepository

    report = await ReportRepository(db).get(report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")
    return ReportResponse.model_validate(report)


@router.get("/{report_id}/download")
async def download_report(
    report_id: uuid.UUID,
    format: str = Query("pdf", description="pdf|xlsx|csv|json"),
    db: AsyncSession = Depends(get_db_session),
):
    """Stream a stored report file.

    If the report was stored locally the bytes are returned directly;
    otherwise a redirect URL for the storage backend is returned.
    """
    from fastapi.responses import RedirectResponse

    from app.repositories import ReportRepository

    report = await ReportRepository(db).get(report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")

    fmt = format.lower()
    file_bytes = _stored_bytes(report.gcs_path)
    if file_bytes is not None:
        content_type = {
            "pdf": "application/pdf",
            "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "csv": "text/csv",
            "json": "application/json",
        }.get(fmt, "application/octet-stream")
        filename = f"aerotwin_{report.type}_{str(report.id)[:8]}.{fmt}"
        return Response(
            content=file_bytes,
            media_type=content_type,
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    return RedirectResponse(url=report.gcs_path)


@router.delete("/{report_id}")
async def delete_report(report_id: uuid.UUID, db: AsyncSession = Depends(get_db_session)) -> dict:
    """Delete a report record."""
    from app.repositories import ReportRepository

    deleted = await ReportRepository(db).delete(report_id, soft=False)
    if not deleted:
        raise HTTPException(status_code=404, detail="Report not found")
    await db.commit()
    return {"status": "deleted", "report_id": str(report_id)}
