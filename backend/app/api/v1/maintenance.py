"""Maintenance prediction routes."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db_session

router = APIRouter()


@router.get("/predictions")
async def list_predictions(db: AsyncSession = Depends(get_db_session)):
    return {"message": "List maintenance predictions"}


@router.get("/predictions/towers/{tower_id}")
async def get_tower_predictions(tower_id: str, db: AsyncSession = Depends(get_db_session)):
    return {"message": f"Predictions for tower {tower_id}"}


@router.get("/high-risk")
async def get_high_risk_predictions(db: AsyncSession = Depends(get_db_session)):
    return {"message": "High risk predictions"}
