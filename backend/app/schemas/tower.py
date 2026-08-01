"""Tower Pydantic schemas."""

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class TowerBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    tower_type: str = Field(..., max_length=50)
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    height: float = Field(..., gt=0)
    region: str = Field(..., max_length=100)
    status: str = Field(default="active")
    tower_metadata: dict = Field(default_factory=dict, alias="metadata")
    owner: str | None = None
    installed_at: date | None = None


class TowerCreate(TowerBase):
    pass


class TowerUpdate(BaseModel):
    name: str | None = None
    tower_type: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    height: float | None = None
    region: str | None = None
    status: str | None = None
    tower_metadata: dict | None = Field(default=None, alias="metadata")
    owner: str | None = None
    installed_at: date | None = None


class TowerResponse(TowerBase):
    id: UUID
    twin_version: int
    created_by: UUID | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TowerListResponse(BaseModel):
    items: list[TowerResponse]
    total: int
    page: int
    size: int
    pages: int
