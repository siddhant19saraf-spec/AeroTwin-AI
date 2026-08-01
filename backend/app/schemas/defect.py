"""Defect Pydantic schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DefectBase(BaseModel):
    inspection_id: UUID
    tower_id: UUID
    image_id: UUID | None = None
    component: str = Field(..., max_length=100)
    defect_type: str = Field(..., max_length=100)
    severity: str = Field(default="medium")
    confidence_score: float = Field(..., ge=0, le=1)
    description: str | None = None
    ai_metadata: dict | None = None
    status: str = Field(default="open")


class DefectCreate(DefectBase):
    pass


class DefectUpdate(BaseModel):
    severity: str | None = None
    description: str | None = None
    status: str | None = None
    resolved_by: UUID | None = None
    resolved_at: datetime | None = None


class DefectResponse(DefectBase):
    id: UUID
    resolved_at: datetime | None = None
    resolved_by: UUID | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DefectListResponse(BaseModel):
    items: list[DefectResponse]
    total: int
    page: int
    size: int
    pages: int
