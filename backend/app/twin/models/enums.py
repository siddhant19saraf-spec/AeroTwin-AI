"""Enumerations for the Digital Twin Engine."""

from enum import Enum


class RiskLevel(str, Enum):
    critical = "critical"
    high = "high"
    medium = "medium"
    low = "low"
    negligible = "negligible"

    @property
    def numeric(self) -> int:
        return {"critical": 5, "high": 4, "medium": 3, "low": 2, "negligible": 1}.get(self.value, 0)

    @property
    def color(self) -> str:
        return {"critical": "#dc2626", "high": "#ea580c", "medium": "#ca8a04", "low": "#65a30d", "negligible": "#16a34a"}.get(self.value, "#6b7280")


class HealthStatus(str, Enum):
    excellent = "excellent"
    good = "good"
    fair = "fair"
    poor = "poor"
    critical = "critical"

    @property
    def numeric(self) -> int:
        return {"excellent": 5, "good": 4, "fair": 3, "poor": 2, "critical": 1}.get(self.value, 0)

    @property
    def color(self) -> str:
        return {"excellent": "#16a34a", "good": "#65a30d", "fair": "#ca8a04", "poor": "#ea580c", "critical": "#dc2626"}.get(self.value, "#6b7280")


class SyncEventType(str, Enum):
    inspection_completed = "inspection_completed"
    defect_detected = "defect_detected"
    maintenance_completed = "maintenance_completed"
    maintenance_scheduled = "maintenance_scheduled"
    health_recalculated = "health_recalculated"
    risk_recalculated = "risk_recalculated"
    twin_snapshot_created = "twin_snapshot_created"
    twin_rolled_back = "twin_rolled_back"
    weather_alert = "weather_alert"
    prediction_generated = "prediction_generated"
    report_generated = "report_generated"
    manual_update = "manual_update"


SYNC_EVENT_PRIORITY: dict[str, int] = {
    "inspection_completed": 10,
    "defect_detected": 9,
    "maintenance_completed": 8,
    "health_recalculated": 7,
    "risk_recalculated": 6,
    "twin_snapshot_created": 5,
    "weather_alert": 4,
    "prediction_generated": 3,
    "report_generated": 2,
    "manual_update": 1,
}


class TwinComponent(str, Enum):
    structural = "structural"
    electrical = "electrical"
    mechanical = "mechanical"
    environmental = "environmental"
    communication = "communication"


HEALTH_BANDS: dict[str, tuple[float, float]] = {
    "excellent": (90.0, 100.0),
    "good": (75.0, 89.99),
    "fair": (50.0, 74.99),
    "poor": (25.0, 49.99),
    "critical": (0.0, 24.99),
}
