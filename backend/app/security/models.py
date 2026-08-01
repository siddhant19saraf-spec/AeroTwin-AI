from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class SecurityEvent(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    event_type: str
    severity: str = "info"
    actor: str = "system"
    actor_type: str = "system"
    resource: str | None = None
    resource_id: str | None = None
    details: dict[str, Any] = {}
    ip_address: str | None = None
    user_agent: str | None = None
    request_id: str | None = None
    correlation_id: str | None = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    workflow_id: str | None = None


class APIKey(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    key_hash: str
    key_prefix: str
    name: str
    role: str = "viewer"
    permissions: list[str] = []
    scopes: list[str] = []
    is_active: bool = True
    expires_at: datetime | None = None
    created_by: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    last_used_at: datetime | None = None
    allowed_ips: list[str] = []
    rate_limit_multiplier: float = 1.0


class PermissionCheck(BaseModel):
    actor_id: str
    actor_type: str
    role: str | None = None
    permissions: list[str] = []
    resource: str
    resource_id: str | None = None
    action: str
    attributes: dict[str, Any] = {}
    context: dict[str, Any] = {}


class AccessPolicy(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    description: str = ""
    effect: str = "allow"
    roles: list[str] = []
    permissions: list[str] = []
    resources: list[str] = []
    conditions: dict[str, Any] = {}
    priority: int = 100
    is_active: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class SecurityContext(BaseModel):
    user_id: str | None = None
    role: str | None = None
    permissions: list[str] = []
    is_authenticated: bool = False
    is_service: bool = False
    mfa_verified: bool = False
    ip_address: str | None = None
    user_agent: str | None = None
    session_id: str | None = None
    api_key_id: str | None = None
