"""Inspection Pydantic schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class InspectionBase(BaseModel):
    mission_id: UUID
    tower_id: UUID
    status: str = Field(default="pending")


class InspectionCreate(InspectionBase):
    pass


class InspectionUpdate(BaseModel):
    status: str | None = None
    agent_summary: str | None = None
    severity: str | None = None
    total_defects: int | None = None
    human_reviewed: bool | None = None
    reviewed_by: UUID | None = None
    reviewed_at: datetime | None = None


class InspectionResponse(InspectionBase):
    id: UUID
    agent_summary: str | None = None
    severity: str | None = None
    total_defects: int
    human_reviewed: bool
    reviewed_by: UUID | None = None
    reviewed_at: datetime | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class InspectionImageResponse(BaseModel):
    id: UUID
    inspection_id: UUID
    gcs_path: str
    thumbnail_path: str | None = None
    original_filename: str | None = None
    file_size_bytes: int | None = None
    content_type: str | None = None
    width: int | None = None
    height: int | None = None
    defect_label: str | None = None
    confidence_score: float | None = None
    bbox_coords: dict | None = None
    is_annotated: bool
    annotated_gcs_path: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class InspectionListResponse(BaseModel):
    items: list[InspectionResponse]
    total: int
    page: int
    size: int
    pages: int
