"""String-based enumerations for domain model fields."""

from enum import Enum


class MissionStatus(str, Enum):
    DRAFT = "draft"
    SCHEDULED = "scheduled"
    IN_FLIGHT = "in_flight"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class InspectionStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class DefectSeverity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class DefectStatus(str, Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    FALSE_POSITIVE = "false_positive"


class TowerStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    MAINTENANCE = "maintenance"
    DECOMMISSIONED = "decommissioned"


class UserRole(str, Enum):
    SUPER_ADMIN = "super_admin"
    ADMIN = "admin"
    ENGINEER = "engineer"
    VIEWER = "viewer"
    PILOT = "pilot"


class ReportType(str, Enum):
    INSPECTION = "inspection"
    EXECUTIVE = "executive"
    MAINTENANCE = "maintenance"
    COMPLIANCE = "compliance"


class NotificationType(str, Enum):
    DEFECT_DETECTED = "defect_detected"
    INSPECTION_COMPLETE = "inspection_complete"
    MISSION_STATUS = "mission_status"
    MAINTENANCE_ALERT = "maintenance_alert"
    SYSTEM = "system"
    REPORT_READY = "report_ready"


class AuditAction(str, Enum):
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    LOGIN = "login"
    LOGOUT = "logout"
    EXPORT = "export"
    REVIEW = "review"
