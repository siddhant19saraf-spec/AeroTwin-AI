"""Notification management routes."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db_session

router = APIRouter()


@router.get("")
async def list_notifications(db: AsyncSession = Depends(get_db_session)):
    return {"message": "List notifications"}


@router.get("/unread-count")
async def unread_notification_count(db: AsyncSession = Depends(get_db_session)):
    return {"message": "Unread count"}


@router.patch("/{notification_id}/read")
async def mark_notification_read(notification_id: str, db: AsyncSession = Depends(get_db_session)):
    return {"message": f"Mark notification {notification_id} as read"}


@router.post("/read-all")
async def mark_all_notifications_read(db: AsyncSession = Depends(get_db_session)):
    return {"message": "Mark all as read"}
