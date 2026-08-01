"""Pydantic schemas for request/response validation."""

from app.schemas.audit_log import AuditLogListResponse, AuditLogResponse
from app.schemas.common import ErrorResponse, HealthResponse, PaginatedResponse, SuccessResponse
from app.schemas.defect import DefectCreate, DefectListResponse, DefectResponse, DefectUpdate
from app.schemas.digital_twin import (
    DigitalTwinStateCreate,
    DigitalTwinStateListResponse,
    DigitalTwinStateResponse,
)
from app.schemas.inspection import (
    InspectionCreate,
    InspectionImageResponse,
    InspectionListResponse,
    InspectionResponse,
    InspectionUpdate,
)
from app.schemas.maintenance import (
    MaintenancePredictionCreate,
    MaintenancePredictionListResponse,
    MaintenancePredictionResponse,
)
from app.schemas.mission import MissionCreate, MissionListResponse, MissionResponse, MissionUpdate
from app.schemas.notification import (
    NotificationCreate,
    NotificationListResponse,
    NotificationResponse,
    NotificationUpdate,
)
from app.schemas.report import ReportCreate, ReportListResponse, ReportResponse
from app.schemas.tower import TowerCreate, TowerListResponse, TowerResponse, TowerUpdate
from app.schemas.user import UserCreate, UserListResponse, UserResponse, UserUpdate

__all__ = [
    "AuditLogListResponse",
    "AuditLogResponse",
    "DefectCreate",
    "DefectListResponse",
    "DefectResponse",
    "DefectUpdate",
    "DigitalTwinStateCreate",
    "DigitalTwinStateListResponse",
    "DigitalTwinStateResponse",
    "ErrorResponse",
    "HealthResponse",
    "InspectionCreate",
    "InspectionImageResponse",
    "InspectionListResponse",
    "InspectionResponse",
    "InspectionUpdate",
    "MaintenancePredictionCreate",
    "MaintenancePredictionListResponse",
    "MaintenancePredictionResponse",
    "MissionCreate",
    "MissionListResponse",
    "MissionResponse",
    "MissionUpdate",
    "NotificationCreate",
    "NotificationListResponse",
    "NotificationResponse",
    "NotificationUpdate",
    "PaginatedResponse",
    "ReportCreate",
    "ReportListResponse",
    "ReportResponse",
    "SuccessResponse",
    "TowerCreate",
    "TowerListResponse",
    "TowerResponse",
    "TowerUpdate",
    "UserCreate",
    "UserListResponse",
    "UserResponse",
    "UserUpdate",
]
