"""Maintenance Prediction Pydantic schemas."""

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class MaintenancePredictionCreate(BaseModel):
    tower_id: UUID
    component: str = Field(..., max_length=100)
    rul_days: int | None = None
    risk_score: float | None = Field(default=None, ge=0, le=100)
    confidence: float | None = Field(default=None, ge=0, le=1)
    next_recommended_date: date | None = None
    model_version: str | None = None
    input_snapshot: dict | None = None


class MaintenancePredictionResponse(BaseModel):
    id: UUID
    tower_id: UUID
    component: str
    rul_days: int | None = None
    risk_score: float | None = None
    confidence: float | None = None
    next_recommended_date: date | None = None
    model_version: str | None = None
    input_snapshot: dict | None = None
    generated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MaintenancePredictionListResponse(BaseModel):
    items: list[MaintenancePredictionResponse]
    total: int
    page: int
    size: int
    pages: int
