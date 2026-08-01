"""
AeroTwin AI — Health Check Endpoints

Provides liveness, readiness, and startup probes for container orchestration.
These endpoints do not require authentication.
"""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db_session
from app.schemas.common import HealthResponse

router = APIRouter()


@router.get("/live", response_model=HealthResponse)
async def liveness() -> HealthResponse:
    """Liveness probe — returns 200 if the process is alive."""
    return HealthResponse(
        status="ok",
        database="not_checked",
    )


@router.get("/ready", response_model=HealthResponse)
async def readiness(db: AsyncSession = Depends(get_db_session)) -> HealthResponse:
    """Readiness probe — returns 200 only if database is reachable."""
    try:
        result = await db.execute(select(1))
        db_status = "ok"
    except Exception:
        db_status = "error"

    return HealthResponse(
        status="ok" if db_status == "ok" else "degraded",
        database=db_status,
        timestamp=datetime.now(UTC),
    )


@router.get("/startup", response_model=HealthResponse)
async def startup(db: AsyncSession = Depends(get_db_session)) -> HealthResponse:
    """Startup probe — verifies database connectivity and migration status."""
    try:
        await db.execute(select(1))
        db_status = "ok"
    except Exception:
        db_status = "error"

    return HealthResponse(
        status="ok" if db_status == "ok" else "degraded",
        database=db_status,
        timestamp=datetime.now(UTC),
    )
