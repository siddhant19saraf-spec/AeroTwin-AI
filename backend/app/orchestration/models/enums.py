from enum import IntEnum, StrEnum


class WorkflowType(StrEnum):
    INSPECTION_PIPELINE = "inspection_pipeline"
    PREDICTIVE_ANALYSIS = "predictive_analysis"
    DIGITAL_TWIN_SYNC = "digital_twin_sync"
    REPORT_GENERATION = "report_generation"
    FLEET_ANALYSIS = "fleet_analysis"
    WEATHER_ASSESSMENT = "weather_assessment"
    SAFETY_COMPLIANCE = "safety_compliance"
    MISSION_PLANNING = "mission_planning"
    NOTIFICATION_SEND = "notification_send"
    MAINTENANCE_SCHEDULE = "maintenance_schedule"
    IMAGE_PROCESSING = "image_processing"
    BATCH_INSPECTION = "batch_inspection"


class WorkflowStatus(StrEnum):
    PENDING = "pending"
    QUEUED = "queued"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    RETRYING = "retrying"
    TIMEOUT = "timeout"
    ROLLING_BACK = "rolling_back"


class TaskStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"
    RETRYING = "retrying"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"


class TaskPriority(IntEnum):
    CRITICAL = 0
    HIGH = 1
    MEDIUM = 2
    LOW = 3
    BACKGROUND = 4


class ExecutionMode(StrEnum):
    SEQUENTIAL = "sequential"
    PARALLEL = "parallel"
    DYNAMIC = "dynamic"


class RetryStrategy(StrEnum):
    FIXED = "fixed"
    EXPONENTIAL_BACKOFF = "exponential_backoff"
    LINEAR_BACKOFF = "linear_backoff"
    IMMEDIATE = "immediate"


class AgentRole(StrEnum):
    WEATHER_INTELLIGENCE = "weather_intelligence"
    MISSION_PLANNER = "mission_planner"
    VISION_INSPECTOR = "vision_inspector"
    DIGITAL_TWIN = "digital_twin"
    PREDICTIVE_MAINTENANCE = "predictive_maintenance"
    SAFETY_COMPLIANCE = "safety_compliance"
    EXECUTIVE_REPORTING = "executive_reporting"
    ORCHESTRATOR = "orchestrator"


class NotificationChannel(StrEnum):
    EMAIL = "email"
    IN_APP = "in_app"
    PUSH = "push"
    WEBHOOK = "webhook"
    SLACK = "slack"
    TEAMS = "teams"


class NotificationPriority(StrEnum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    CRITICAL = "critical"


class MetricType(StrEnum):
    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"
    TIMING = "timing"


class EventCategory(StrEnum):
    INSPECTION = "inspection"
    PREDICTION = "prediction"
    MAINTENANCE = "maintenance"
    NOTIFICATION = "notification"
    WORKFLOW = "workflow"
    AGENT = "agent"
    SYSTEM = "system"
    AUDIT = "audit"
    ERROR = "error"
