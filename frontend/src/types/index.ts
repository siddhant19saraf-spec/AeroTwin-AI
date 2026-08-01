/**
 * AeroTwin AI — Shared Type Definitions
 *
 * Core domain types used across the application.
 * Future phases will expand these with additional fields.
 */

export type Role = "super_admin" | "admin" | "engineer" | "pilot" | "viewer" | "auditor";

export type TowerStatus = "active" | "inactive" | "decommissioned" | "under_maintenance";
export type TowerType = "monopole" | "lattice" | "guyed" | "rooftop" | "camouflaged";

export type MissionStatus =
  | "draft"
  | "scheduled"
  | "in_progress"
  | "completed"
  | "failed"
  | "cancelled";

export type InspectionStatus = "pending" | "processing" | "completed" | "failed" | "review_required";
export type Severity = "low" | "medium" | "high" | "critical";
export type DefectStatus = "open" | "acknowledged" | "in_progress" | "resolved" | "false_positive";
export type ReportType = "inspection" | "executive" | "weekly" | "monthly" | "compliance";
export type NotificationType =
  | "mission_complete"
  | "defect_found"
  | "report_ready"
  | "prediction_alert"
  | "compliance_violation"
  | "system_alert"
  | "invitation";

export interface User {
  id: string;
  email: string;
  display_name: string;
  role: Role;
  region: string | null;
  avatar_url: string | null;
  is_active: boolean;
  last_login_at: string | null;
  created_at: string;
  demo?: boolean;
}

export interface Tower {
  id: string;
  name: string;
  tower_type: TowerType;
  latitude: number;
  longitude: number;
  height: number;
  region: string;
  status: TowerStatus;
  metadata: Record<string, unknown>;
  twin_version: number;
  owner: string | null;
  installed_at: string | null;
  created_at: string;
}

export interface Waypoint {
  lat: number;
  lng: number;
  alt: number;
  index: number;
}

export interface Mission {
  id: string;
  tower_id: string;
  pilot_id: string | null;
  name: string;
  status: MissionStatus;
  waypoints: Waypoint[];
  flight_params: Record<string, unknown>;
  drone_type: string | null;
  scheduled_at: string | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
}

export interface Inspection {
  id: string;
  mission_id: string;
  tower_id: string;
  status: InspectionStatus;
  agent_summary: string | null;
  severity: Severity | null;
  total_defects: number;
  human_reviewed: boolean;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
}

export interface Defect {
  id: string;
  inspection_id: string;
  tower_id: string;
  image_id: string | null;
  component: string;
  defect_type: string;
  severity: Severity;
  confidence_score: number;
  description: string | null;
  status: DefectStatus;
  created_at: string;
}

export interface DigitalTwinState {
  id: string;
  tower_id: string;
  version: number;
  snapshot: Record<string, unknown>;
  delta: Record<string, unknown> | null;
  health_score: number | null;
  component_scores: Record<string, number> | null;
  created_at: string;
}

export interface MaintenancePrediction {
  id: string;
  tower_id: string;
  component: string;
  rul_days: number | null;
  risk_score: number | null;
  confidence: number | null;
  next_recommended_date: string | null;
  generated_at: string;
}

export type FailureCategory =
  | "structural" | "electrical" | "mechanical" | "environmental"
  | "communication" | "corrosion" | "fatigue" | "overload"
  | "weather_related" | "unknown";

export type MaintenancePriority =
  | "immediate" | "urgent" | "scheduled" | "planned" | "monitor";

export type ForecastInterval =
  | "next_week" | "next_month" | "next_quarter" | "next_year";

export type WearLevel =
  | "new" | "minor" | "moderate" | "severe" | "end_of_life";

export interface FailurePrediction {
  component: string;
  failure_category: FailureCategory;
  failure_severity: Severity;
  probability: number;
  expected_failure_window_start: string | null;
  expected_failure_window_end: string | null;
  confidence_score: number;
  contributing_factors: string[];
  explanation: string | null;
}

export interface RULPrediction {
  component: string;
  rul_days: number;
  wear_level: WearLevel;
  health_trend: "improving" | "stable" | "declining";
  expected_replacement_date: string | null;
  confidence_score: number;
  explanation: string | null;
}

export interface MaintenanceRecommendation {
  component: string;
  priority: MaintenancePriority;
  recommendation: string;
  recommended_action: string;
  recommended_window_start: string | null;
  recommended_window_end: string | null;
  estimated_duration_hours: number | null;
  required_skills: string[];
  replacement_parts: string[];
  reasoning: string | null;
}

export interface BusinessImpact {
  component: string;
  estimated_repair_cost: number;
  estimated_downtime_hours: number;
  estimated_downtime_cost: number;
  estimated_risk_cost: number;
  total_estimated_cost: number;
  operational_impact: string | null;
  priority_score: number;
  explanation: string | null;
}

export interface RiskForecast {
  interval: ForecastInterval;
  days: number;
  predicted_risk_score: number;
  risk_level: string;
  confidence_score: number;
  key_drivers: string[];
}

export interface HealthForecast {
  interval: ForecastInterval;
  days: number;
  predicted_health_score: number;
  health_status: string;
  confidence_score: number;
  key_factors: string[];
}

export interface ComponentPrediction {
  component: string;
  failure: FailurePrediction | null;
  rul: RULPrediction | null;
  recommendation: MaintenanceRecommendation | null;
  impact: BusinessImpact | null;
  risk_forecasts: RiskForecast[];
  health_forecasts: HealthForecast[];
}

export interface FleetPredictionResult {
  tower_id: string;
  generated_at: string;
  predictions: ComponentPrediction[];
  overall_fleet_risk_score: number | null;
  overall_fleet_health_score: number | null;
  critical_count: number;
  urgent_count: number;
  total_estimated_repair_cost: number;
  total_estimated_downtime_hours: number;
}

export interface Report {
  id: string;
  tower_id: string | null;
  type: ReportType;
  title: string;
  gcs_path: string;
  file_size_bytes: number | null;
  page_count: number | null;
  generated_at: string;
}

export interface Notification {
  id: string;
  user_id: string;
  type: NotificationType;
  title: string;
  message: string | null;
  data: Record<string, unknown> | null;
  is_read: boolean;
  created_at: string;
}

export interface PredictionInput {
  tower_id: string;
  tower_name?: string;
  component?: string;
  install_date?: string;
  last_inspection?: string;
  cycles?: number;
  stress_level?: number;
  weather_exposure?: string;
  defects?: Record<string, unknown>[];
  health_score?: number | null;
  component_scores?: Record<string, number> | null;
  days_since_last_inspection?: number;
  days_since_last_maintenance?: number;
  overdue_maintenance_count?: number;
  weather_deterioration_factor?: number;
  tower_age_years?: number;
  tower_type?: string | null;
}

export interface PredictionHistoryResponse {
  items: unknown[];
  total: number;
  page: number;
  size: number;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  size: number;
  pages: number;
}

export interface ApiError {
  error: string;
  message: string;
  request_id: string | null;
}
