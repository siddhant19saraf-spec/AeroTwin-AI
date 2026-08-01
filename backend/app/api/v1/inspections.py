"""Inspection management routes."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db_session

router = APIRouter()


@router.get("")
async def list_inspections(db: AsyncSession = Depends(get_db_session)):
    return {"message": "List inspections"}


@router.get("/{inspection_id}")
async def get_inspection(inspection_id: str, db: AsyncSession = Depends(get_db_session)):
    return {"message": f"Get inspection {inspection_id}"}


@router.get("/{inspection_id}/defects")
async def get_inspection_defects(inspection_id: str, db: AsyncSession = Depends(get_db_session)):
    return {"message": f"Inspection {inspection_id} defects"}


@router.get("/{inspection_id}/images")
async def get_inspection_images(inspection_id: str, db: AsyncSession = Depends(get_db_session)):
    return {"message": f"Inspection {inspection_id} images"}


@router.post("/{inspection_id}/review")
async def review_inspection(inspection_id: str, db: AsyncSession = Depends(get_db_session)):
    return {"message": f"Review inspection {inspection_id}"}
