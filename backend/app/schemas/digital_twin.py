"""Digital Twin Pydantic schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DigitalTwinStateCreate(BaseModel):
    tower_id: UUID
    version: int
    snapshot: dict
    delta: dict | None = None
    health_score: float | None = Field(default=None, ge=0, le=100)
    component_scores: dict | None = None
    created_by_agent: str | None = None


class DigitalTwinStateResponse(BaseModel):
    id: UUID
    tower_id: UUID
    version: int
    snapshot: dict
    delta: dict | None = None
    health_score: float | None = None
    component_scores: dict | None = None
    created_by_agent: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DigitalTwinStateListResponse(BaseModel):
    items: list[DigitalTwinStateResponse]
    total: int
    page: int
    size: int
    pages: int
