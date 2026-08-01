"""Admin-only management routes."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db_session

router = APIRouter()


@router.get("/audit-logs")
async def list_audit_logs(db: AsyncSession = Depends(get_db_session)):
    return {"message": "List audit logs"}


@router.get("/audit-logs/{log_id}")
async def get_audit_log(log_id: str, db: AsyncSession = Depends(get_db_session)):
    return {"message": f"Audit log {log_id}"}


@router.get("/stats")
async def system_stats(db: AsyncSession = Depends(get_db_session)):
    return {"message": "System statistics"}


@router.get("/health/all")
async def all_health_checks():
    return {"message": "All health checks"}
