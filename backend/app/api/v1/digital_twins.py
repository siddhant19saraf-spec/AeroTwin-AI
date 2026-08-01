"""Digital Twin management routes."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db_session

router = APIRouter()


@router.get("/towers/{tower_id}/state")
async def get_twin_state(tower_id: str, db: AsyncSession = Depends(get_db_session)):
    return {"message": f"Twin state for tower {tower_id}"}


@router.get("/towers/{tower_id}/history")
async def get_twin_history(tower_id: str, db: AsyncSession = Depends(get_db_session)):
    return {"message": f"Twin history for tower {tower_id}"}


@router.post("/towers/{tower_id}/sync")
async def sync_twin(tower_id: str, db: AsyncSession = Depends(get_db_session)):
    return {"message": f"Sync twin for tower {tower_id}"}
