"""Audit trail API — query, export, and stats for compliance.

Access is restricted to the auditor role and administrators via
``audit:read`` / ``audit:export`` permissions.
"""

from fastapi import APIRouter, Depends, Query

from app.audit.models import AuditEntry, AuditQuery
from app.audit.recorder import get_audit_recorder
from app.auth.dependencies import require_permission
from app.schemas.common import SuccessResponse
from app.security.monitoring import get_security_monitor

router = APIRouter()


@router.get("/entries", response_model=list[AuditEntry])
async def audit_list_entries(
    actor: str | None = None,
    action: str | None = None,
    resource_type: str | None = None,
    resource_id: str | None = None,
    status: str | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    current_user=Depends(require_permission("audit:read")),
):
    """List audit trail entries with filters (auditor/admin only)."""
    from datetime import datetime

    def _parse(value: str | None):
        if not value:
            return None
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None

    query = AuditQuery(
        actor=actor,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        status=status,
        start_time=_parse(start_time),
        end_time=_parse(end_time),
        page=page,
        page_size=page_size,
    )
    recorder = get_audit_recorder()
    return await recorder.query(query)


@router.get("/entries/{entry_id}", response_model=AuditEntry | None)
async def audit_get_entry(
    entry_id: str,
    current_user=Depends(require_permission("audit:read")),
):
    """Fetch a single audit entry by ID."""
    recorder = get_audit_recorder()
    return await recorder.get_by_id(entry_id)


@router.get("/export", response_model=list[AuditEntry])
async def audit_export(
    start_time: str | None = None,
    end_time: str | None = None,
    current_user=Depends(require_permission("audit:export")),
):
    """Export the full audit trail within an optional time range."""
    from datetime import datetime

    def _parse(value: str | None):
        if not value:
            return None
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None

    recorder = get_audit_recorder()
    return await recorder.export(start=_parse(start_time), end=_parse(end_time))


@router.get("/stats", response_model=dict)
async def audit_stats(
    current_user=Depends(require_permission("audit:read")),
):
    """Audit trail aggregate statistics."""
    recorder = get_audit_recorder()
    return await recorder.get_stats()


@router.get("/security-events", response_model=list)
async def audit_security_events(
    minutes: int = Query(60, ge=1, le=1440),
    current_user=Depends(require_permission("audit:read")),
):
    """Recent security events from the security monitor."""
    monitor = get_security_monitor()
    events = await monitor.get_events()
    return [e for e in events if e.severity in ("critical", "warning")]


@router.delete("/entries", response_model=SuccessResponse)
async def audit_clear(
    current_user=Depends(require_permission("audit:export")),
):
    """Clear the in-memory audit trail (compliance officer only)."""
    recorder = get_audit_recorder()
    await recorder.clear()
    return SuccessResponse(message="Audit trail cleared")
