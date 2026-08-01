"""Report Pydantic schemas."""

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ReportBase(BaseModel):
    tower_id: UUID | None = None
    type: str = Field(..., max_length=20)
    title: str = Field(..., max_length=500)
    gcs_path: str = Field(..., max_length=1024)
    preview_gcs_path: str | None = None
    file_size_bytes: int | None = None
    page_count: int | None = None
    generated_by_agent: str | None = None
    report_metadata: dict | None = Field(default=None, alias="metadata")
    date_from: date | None = None
    date_to: date | None = None


class ReportCreate(ReportBase):
    pass


class ReportResponse(ReportBase):
    id: UUID
    generated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ReportListResponse(BaseModel):
    items: list[ReportResponse]
    total: int
    page: int
    size: int
    pages: int
