"""User Pydantic schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserBase(BaseModel):
    email: EmailStr
    display_name: str = Field(..., min_length=1, max_length=255)
    role: str = Field(default="viewer")
    region: str | None = None
    avatar_url: str | None = None
    preferences: dict = Field(default_factory=dict)
    is_active: bool = True


class UserCreate(UserBase):
    password: str = Field(..., min_length=12, max_length=128)


class UserUpdate(BaseModel):
    display_name: str | None = None
    role: str | None = None
    region: str | None = None
    avatar_url: str | None = None
    preferences: dict | None = None
    is_active: bool | None = None


class UserResponse(UserBase):
    id: UUID
    last_login_at: datetime | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UserListResponse(BaseModel):
    items: list[UserResponse]
    total: int
    page: int
    size: int
    pages: int
