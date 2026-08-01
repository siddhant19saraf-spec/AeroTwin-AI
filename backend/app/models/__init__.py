"""SQLAlchemy ORM models — import all models so Alembic detects them."""

from app.models.audit_log import AuditLog
from app.models.base import Base
from app.models.camera import CameraConfig, Media
from app.models.defect import Defect
from app.models.digital_twin import DigitalTwinState
from app.models.drone import (
    ConnectionHistory,
    Drone,
    DroneImage,
    DroneStatusRecord,
    FlightLog,
    TelemetryRecord,
)
from app.models.executive import ReportExport, ScheduledReport
from app.models.inspection import Inspection, InspectionImage
from app.models.maintenance import MaintenancePrediction
from app.models.mission import Mission
from app.models.mlops import (
    MLDataset,
    MLModel,
    ModelDeployment,
    ModelExplanation,
    PredictionFeedback,
    PredictionMetric,
    TrainingJob,
)
from app.models.notification import Notification
from app.models.observability import (
    OpsAlert,
    OpsAlertRule,
    OpsIncident,
    OpsIncidentTimelineEntry,
    OpsLogRecord,
    OpsSpan,
    OpsSystemMetricSnapshot,
)
from app.models.organization import Organization, Team
from app.models.prediction_history import (
    ForecastHistory,
    PredictionHistory,
    RecommendationHistory,
    RiskHistory,
)
from app.models.report import Report
from app.models.tower import Tower
from app.models.twin_events import TwinHealthRecord, TwinSyncLog, TwinTimelineEvent
from app.models.user import User
from app.models.vision import (
    VisionAnnotatedImage,
    VisionDetection,
    VisionInspection,
    VisionQueueItem,
    VisionTimelineEvent,
)
