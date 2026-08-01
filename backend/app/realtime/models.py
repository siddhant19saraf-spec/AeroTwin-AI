from datetime import datetime
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class WSMessage(BaseModel):
    type: str
    data: dict[str, Any] = {}
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    message_id: str = Field(default_factory=lambda: str(uuid4()))
    correlation_id: str | None = None
    room: str | None = None


class WSConnectionInfo(BaseModel):
    client_id: str
    connected_at: datetime = Field(default_factory=datetime.utcnow)
    rooms: list[str] = []
    user_id: str | None = None
    ip_address: str | None = None
    user_agent: str | None = None


class SSEMessage(BaseModel):
    event: str
    data: dict[str, Any]
    id: str | None = None
    retry: int | None = None
