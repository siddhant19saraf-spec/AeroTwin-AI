"""User management routes."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db_session

router = APIRouter()


@router.get("")
async def list_users(db: AsyncSession = Depends(get_db_session)):
    return {"message": "List users"}


@router.get("/me")
async def get_current_user_profile():
    return {"message": "Current user profile"}


@router.get("/{user_id}")
async def get_user(user_id: str, db: AsyncSession = Depends(get_db_session)):
    return {"message": f"Get user {user_id}"}


@router.patch("/{user_id}")
async def update_user(user_id: str, db: AsyncSession = Depends(get_db_session)):
    return {"message": f"Update user {user_id}"}


@router.delete("/{user_id}")
async def delete_user(user_id: str, db: AsyncSession = Depends(get_db_session)):
    return {"message": f"Delete user {user_id}"}
