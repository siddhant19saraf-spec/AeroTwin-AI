"""Mission Pydantic schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class MissionBase(BaseModel):
    tower_id: UUID
    pilot_id: UUID | None = None
    name: str = Field(..., min_length=1, max_length=255)
    status: str = Field(default="draft")
    waypoints: list = Field(default_factory=list)
    flight_params: dict = Field(default_factory=dict)
    drone_type: str | None = None
    scheduled_at: datetime | None = None


class MissionCreate(MissionBase):
    pass


class MissionUpdate(BaseModel):
    name: str | None = None
    status: str | None = None
    waypoints: list | None = None
    flight_params: dict | None = None
    drone_type: str | None = None
    scheduled_at: datetime | None = None
    error_message: str | None = None


class MissionResponse(MissionBase):
    id: UUID
    started_at: datetime | None = None
    completed_at: datetime | None = None
    error_message: str | None = None
    created_by: UUID | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MissionListResponse(BaseModel):
    items: list[MissionResponse]
    total: int
    page: int
    size: int
    pages: int
