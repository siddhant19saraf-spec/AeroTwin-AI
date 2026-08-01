"""Pydantic schemas for the Digital Twin Engine — state, health, risk, timeline."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.twin.models.enums import HealthStatus, RiskLevel, SyncEventType, TwinComponent


class TwinStateCreate(BaseModel):
    tower_id: UUID
    snapshot: dict
    delta: dict | None = None
    health_score: float | None = Field(default=None, ge=0, le=100)
    component_scores: dict | None = None
    risk_level: str | None = None
    risk_score: float | None = Field(default=None, ge=0, le=100)
    created_by_agent: str | None = None
    event_type: str | None = None


class TwinStateResponse(BaseModel):
    id: UUID
    tower_id: UUID
    version: int
    snapshot: dict
    delta: dict | None = None
    health_score: float | None = None
    component_scores: dict | None = None
    risk_level: str | None = None
    risk_score: float | None = None
    created_by_agent: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TwinStateListResponse(BaseModel):
    items: list[TwinStateResponse]
    total: int
    page: int
    size: int
    pages: int


class TwinDiffResponse(BaseModel):
    tower_id: UUID
    from_version: int
    to_version: int
    health_change: float | None = None
    risk_change: float | None = None
    delta: dict | None = None
    added_keys: list[str] = Field(default_factory=list)
    changed_values: dict[str, dict] = Field(default_factory=dict)
    summary: str | None = None


class ComponentHealth(BaseModel):
    name: TwinComponent
    score: float = Field(ge=0, le=100)
    status: HealthStatus
    trend: str = "stable"
    factors: list[str] = Field(default_factory=list)


class HealthSnapshot(BaseModel):
    tower_id: UUID
    overall_score: float = Field(ge=0, le=100)
    overall_status: HealthStatus
    components: list[ComponentHealth] = Field(default_factory=list)
    trend: str = "stable"
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    calculation_details: dict | None = None


class RiskAssessment(BaseModel):
    tower_id: UUID
    risk_score: float = Field(ge=0, le=100)
    risk_level: RiskLevel
    factors: dict[str, float] = Field(default_factory=dict)
    contributing_issues: list[str] = Field(default_factory=list)
    top_risks: list[str] = Field(default_factory=list)
    last_updated: datetime = Field(default_factory=datetime.utcnow)


class TimelineEntry(BaseModel):
    id: str
    tower_id: UUID
    event_type: SyncEventType
    timestamp: datetime
    description: str
    severity: str | None = None
    actor: str | None = None
    details: dict | None = None
    related_entity_id: str | None = None
    related_entity_type: str | None = None
    version: int | None = None


class TimelineResponse(BaseModel):
    tower_id: UUID
    entries: list[TimelineEntry] = Field(default_factory=list)
    total: int = 0
    page: int = 1
    size: int = 20


class TwinSearchResult(BaseModel):
    tower_id: UUID
    tower_name: str
    region: str
    status: str
    health_score: float | None = None
    health_status: str | None = None
    risk_level: str | None = None
    last_inspection: datetime | None = None
    defect_count: int = 0
    twin_version: int = 0


class TwinSearchResponse(BaseModel):
    results: list[TwinSearchResult] = Field(default_factory=list)
    total: int = 0
    page: int = 1
    size: int = 20


class SyncResult(BaseModel):
    tower_id: UUID
    version: int
    health_score: float | None = None
    risk_score: float | None = None
    risk_level: str | None = None
    events_emitted: list[str] = Field(default_factory=list)
    status: str = "completed"
    message: str | None = None


class TwinConfigResponse(BaseModel):
    health_weights: dict[str, float]
    health_penalties: dict[str, float]
    risk_thresholds: dict[str, float]
    risk_weights: dict[str, float]
    sync_enabled: bool


class VersionSummary(BaseModel):
    version: int
    health_score: float | None = None
    risk_score: float | None = None
    risk_level: str | None = None
    created_by_agent: str | None = None
    created_at: datetime
    defect_count: int = 0


class VersionListResponse(BaseModel):
    tower_id: UUID
    versions: list[VersionSummary] = Field(default_factory=list)
    total: int = 0
    page: int = 1
    size: int = 20


class SyncLogEntry(BaseModel):
    id: str
    tower_id: UUID
    trigger_event: str
    status: str
    health_score_before: float | None = None
    health_score_after: float | None = None
    risk_score_before: float | None = None
    risk_score_after: float | None = None
    version_before: int | None = None
    version_after: int | None = None
    defect_count: int = 0
    events_emitted: list[str] = Field(default_factory=list)
    created_by_agent: str | None = None
    error_message: str | None = None
    duration_ms: float | None = None
    created_at: datetime


class SyncLogListResponse(BaseModel):
    tower_id: UUID
    logs: list[SyncLogEntry] = Field(default_factory=list)
    total: int = 0
    page: int = 1
    size: int = 20


class TwinWebSocketEvent(BaseModel):
    event_type: str
    tower_id: UUID
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    data: dict = Field(default_factory=dict)


class SyncFromVisionRequest(BaseModel):
    tower_id: UUID
    inspection_id: str
    defects: list[dict] = Field(default_factory=list)
    detection_count: int = 0
    created_by_agent: str = "vision_engine"
