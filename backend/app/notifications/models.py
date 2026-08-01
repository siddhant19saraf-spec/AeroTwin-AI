from datetime import datetime
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

from app.orchestration.models.enums import NotificationChannel, NotificationPriority


class NotificationMessage(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    channel: NotificationChannel
    title: str
    body: str
    priority: NotificationPriority = NotificationPriority.NORMAL
    user_id: str | None = None
    email: str | None = None
    push_token: str | None = None
    webhook_url: str | None = None
    data: dict[str, Any] = {}
    template: str | None = None
    template_data: dict[str, Any] = {}
    created_at: datetime = Field(default_factory=datetime.utcnow)
    workflow_id: str | None = None
    correlation_id: str | None = None


class DeliveryResult(BaseModel):
    notification_id: str
    channel: NotificationChannel
    status: str
    delivered_at: datetime | None = None
    error: str | None = None
    attempts: int = 1
    provider_response: dict[str, Any] = {}
