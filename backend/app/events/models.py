from datetime import datetime
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

from app.orchestration.models.enums import EventCategory


class Event(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    type: str
    category: EventCategory
    source: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    data: dict[str, Any] = {}
    metadata: dict[str, Any] = {}
    correlation_id: str | None = None
    workflow_id: str | None = None
    tower_id: str | None = None
    user_id: str | None = None
    agent: str | None = None
    version: str = "1.0"


class EventEnvelope(BaseModel):
    event: Event
    routing_key: str
    delivery_tag: str = Field(default_factory=lambda: str(uuid4()))
    priority: int = 0
    ttl_seconds: int = 3600


class Subscription(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    event_types: list[str]
    handler_name: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    is_active: bool = True


# Standard Event Types
class InspectionCompletedEvent(Event):
    type: str = "inspection.completed"
    category: EventCategory = EventCategory.INSPECTION
    inspection_id: str = ""
    tower_id: str = ""
    defect_count: int = 0
    severity: str = ""
    images_processed: int = 0


class ImageUploadedEvent(Event):
    type: str = "image.uploaded"
    category: EventCategory = EventCategory.INSPECTION
    image_id: str = ""
    tower_id: str = ""
    file_path: str = ""
    file_size_bytes: int = 0
    content_type: str = ""


class PredictionCompletedEvent(Event):
    type: str = "prediction.completed"
    category: EventCategory = EventCategory.PREDICTION
    prediction_id: str = ""
    tower_id: str = ""
    component: str = ""
    rul_days: float = 0.0
    failure_probability: float = 0.0
    confidence: float = 0.0


class HealthUpdatedEvent(Event):
    type: str = "health.updated"
    category: EventCategory = EventCategory.MAINTENANCE
    tower_id: str = ""
    previous_score: float = 0.0
    new_score: float = 0.0
    delta: float = 0.0
    components: dict[str, float] = {}


class RiskChangedEvent(Event):
    type: str = "risk.changed"
    category: EventCategory = EventCategory.MAINTENANCE
    tower_id: str = ""
    previous_level: str = ""
    new_level: str = ""
    risk_score: float = 0.0
    contributing_factors: list[str] = []


class ReportGeneratedEvent(Event):
    type: str = "report.generated"
    category: EventCategory = EventCategory.WORKFLOW
    report_id: str = ""
    tower_id: str = ""
    report_type: str = ""
    gcs_path: str = ""
    page_count: int = 0


class MaintenanceScheduledEvent(Event):
    type: str = "maintenance.scheduled"
    category: EventCategory = EventCategory.MAINTENANCE
    maintenance_id: str = ""
    tower_id: str = ""
    component: str = ""
    scheduled_date: str = ""
    priority: str = ""


class NotificationSentEvent(Event):
    type: str = "notification.sent"
    category: EventCategory = EventCategory.NOTIFICATION
    notification_id: str = ""
    user_id: str = ""
    channel: str = ""
    type: str = ""
    delivery_status: str = ""


class WorkflowStateChangedEvent(Event):
    type: str = "workflow.state_changed"
    category: EventCategory = EventCategory.WORKFLOW
    workflow_id: str = ""
    previous_status: str = ""
    new_status: str = ""
    current_step: str | None = None
    progress: float = 0.0
