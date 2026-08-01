"""Application-wide constants."""

# ── Pagination ──
DEFAULT_PAGE_SIZE: int = 20
MAX_PAGE_SIZE: int = 100

# ── Mission Status ──
MISSION_STATUS_DRAFT: str = "draft"
MISSION_STATUS_SCHEDULED: str = "scheduled"
MISSION_STATUS_IN_FLIGHT: str = "in_flight"
MISSION_STATUS_COMPLETED: str = "completed"
MISSION_STATUS_FAILED: str = "failed"
MISSION_STATUS_CANCELLED: str = "cancelled"

# ── Inspection Status ──
INSPECTION_STATUS_PENDING: str = "pending"
INSPECTION_STATUS_IN_PROGRESS: str = "in_progress"
INSPECTION_STATUS_COMPLETED: str = "completed"
INSPECTION_STATUS_FAILED: str = "failed"

# ── Defect Severity ──
SEVERITY_CRITICAL: str = "critical"
SEVERITY_HIGH: str = "high"
SEVERITY_MEDIUM: str = "medium"
SEVERITY_LOW: str = "low"

# ── Defect Status ──
DEFECT_STATUS_OPEN: str = "open"
DEFECT_STATUS_IN_PROGRESS: str = "in_progress"
DEFECT_STATUS_RESOLVED: str = "resolved"
DEFECT_STATUS_FALSE_POSITIVE: str = "false_positive"

# ── Tower Status ──
TOWER_STATUS_ACTIVE: str = "active"
TOWER_STATUS_INACTIVE: str = "inactive"
TOWER_STATUS_MAINTENANCE: str = "maintenance"
TOWER_STATUS_DECOMMISSIONED: str = "decommissioned"

# ── Report Types ──
REPORT_TYPE_INSPECTION: str = "inspection"
REPORT_TYPE_EXECUTIVE: str = "executive"
REPORT_TYPE_MAINTENANCE: str = "maintenance"
REPORT_TYPE_COMPLIANCE: str = "compliance"

# ── Audit Actions ──
AUDIT_ACTION_CREATE: str = "create"
AUDIT_ACTION_UPDATE: str = "update"
AUDIT_ACTION_DELETE: str = "delete"
AUDIT_ACTION_LOGIN: str = "login"
AUDIT_ACTION_LOGOUT: str = "logout"
AUDIT_ACTION_EXPORT: str = "export"
AUDIT_ACTION_REVIEW: str = "review"
