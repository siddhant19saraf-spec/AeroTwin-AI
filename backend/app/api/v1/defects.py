"""Defect management routes."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db_session

router = APIRouter()


@router.get("")
async def list_defects(db: AsyncSession = Depends(get_db_session)):
    return {"message": "List defects"}


@router.get("/{defect_id}")
async def get_defect(defect_id: str, db: AsyncSession = Depends(get_db_session)):
    return {"message": f"Get defect {defect_id}"}


@router.patch("/{defect_id}")
async def update_defect(defect_id: str, db: AsyncSession = Depends(get_db_session)):
    return {"message": f"Update defect {defect_id}"}


@router.post("/{defect_id}/resolve")
async def resolve_defect(defect_id: str, db: AsyncSession = Depends(get_db_session)):
    return {"message": f"Resolve defect {defect_id}"}
