"""Pydantic models for agent input/output and inter-agent communication."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class InspectionRequest(BaseModel):
    """Input submitted by a user to start an inspection workflow."""
    tower_id: UUID
    mission_id: UUID | None = None
    image_gcs_paths: list[str] = Field(default_factory=list)
    priority: str = Field(default="normal")
    user_id: UUID | None = None
    request_id: str | None = None


class DefectFinding(BaseModel):
    """A single defect identified during inspection."""
    component: str
    defect_type: str
    severity: str
    confidence_score: float = Field(ge=0.0, le=1.0)
    description: str | None = None
    bbox_coords: dict | None = None
    image_gcs_path: str | None = None
    recommendation: str | None = None


class MissionPlan(BaseModel):
    """Output from the Mission Planner Agent."""
    tower_id: UUID
    waypoints: list[dict] = Field(default_factory=list)
    flight_altitude_m: float | None = None
    estimated_duration_min: int | None = None
    drone_type: str | None = None
    weather_score: str | None = None
    is_safe_to_fly: bool = True
    risk_factors: list[str] = Field(default_factory=list)
    summary: str | None = None


class InspectionResult(BaseModel):
    """Output from the Vision Inspection Agent."""
    tower_id: UUID
    mission_id: UUID | None = None
    total_images_analyzed: int = 0
    total_defects_found: int = 0
    defects: list[DefectFinding] = Field(default_factory=list)
    overall_severity: str = "low"
    agent_summary: str | None = None
    confidence_summary: float | None = None


class TwinState(BaseModel):
    """Output from the Digital Twin Agent — current tower snapshot."""
    tower_id: UUID
    health_score: float | None = Field(default=None, ge=0, le=100)
    component_scores: dict = Field(default_factory=dict)
    version: int = 0
    risk_level: str = "unknown"
    status: str = "active"
    last_inspection_date: datetime | None = None
    anomaly_flags: list[str] = Field(default_factory=list)
    summary: str | None = None


class MaintenancePrediction(BaseModel):
    """Output from the Predictive Maintenance Agent."""
    tower_id: UUID
    component: str
    rul_days: int | None = None
    failure_probability: float | None = Field(default=None, ge=0, le=1)
    risk_score: float | None = Field(default=None, ge=0, le=100)
    priority: str = "medium"
    recommended_window_start: datetime | None = None
    business_impact: str | None = None
    recommendation: str | None = None


class WeatherReport(BaseModel):
    """Output from the Weather Intelligence Agent."""
    tower_id: UUID
    location_name: str | None = None
    temperature_c: float | None = None
    wind_speed_kmh: float | None = None
    visibility_km: float | None = None
    precipitation_pct: float | None = None
    is_safe_for_flight: bool = True
    weather_restrictions: list[str] = Field(default_factory=list)
    deterioration_factor: float | None = Field(default=None, ge=0, le=1)
    summary: str | None = None


class SafetyAssessment(BaseModel):
    """Output from the Safety & Compliance Agent."""
    tower_id: UUID
    overall_risk_level: str = "low"
    compliance_status: str = "compliant"
    violations: list[str] = Field(default_factory=list)
    safety_alerts: list[str] = Field(default_factory=list)
    required_approvals: list[str] = Field(default_factory=list)
    is_approved: bool = True
    summary: str | None = None


class ExecutiveReport(BaseModel):
    """Final output — compiled report from the Executive Reporting Agent."""
    tower_id: UUID
    inspection_result: InspectionResult | None = None
    twin_state: TwinState | None = None
    maintenance_predictions: list[MaintenancePrediction] = Field(default_factory=list)
    weather_report: WeatherReport | None = None
    safety_assessment: SafetyAssessment | None = None
    mission_plan: MissionPlan | None = None
    overall_health_score: float | None = None
    key_findings: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    executive_summary: str | None = None
    report_gcs_path: str | None = None
    generated_at: datetime = Field(default_factory=datetime.utcnow)


class ApprovalRequest(BaseModel):
    """A request for human approval on critical actions."""
    action_id: str
    action_type: str
    description: str
    justification: str
    risk_level: str
    requested_by_agent: str
    requires_immediate: bool = False
    approved: bool | None = None
    approved_by: str | None = None
    approved_at: datetime | None = None


class DroneStatus(BaseModel):
    """Output from the Drone Operations Agent — fleet readiness snapshot."""
    drone_id: str | None = None
    readiness: str = "ready"  # ready | degraded | abort
    battery_percentage: float | None = Field(default=None, ge=0, le=100)
    gps_accuracy_m: float | None = None
    within_geofence: bool = True
    within_flight_limits: bool = True
    warnings: list[str] = Field(default_factory=list)
    summary: str | None = None


class NotificationSummary(BaseModel):
    """Output from the Notification Agent — sent alerts and approval requests."""
    notifications_sent: list[dict] = Field(default_factory=list)
    approval_requests: list[dict] = Field(default_factory=list)
    total_sent: int = 0
    total_approvals: int = 0
    summary: str | None = None


class AgentContext(BaseModel):
    """Per-execution context passed through the agent pipeline."""
    workflow_id: str
    request: InspectionRequest
    status: str = "pending"
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    start_time: datetime = Field(default_factory=datetime.utcnow)
    end_time: datetime | None = None
