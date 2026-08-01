export interface DroneInfo {
  id: string;
  uuid: string;
  model: string;
  firmware_version: string;
  autopilot: string;
  connected: boolean;
  battery: number;
  flight_mode: string;
  gps_fix: number;
  satellite_count: number;
  armed: boolean;
  in_air: boolean;
  signal_strength?: number;
  connection_quality?: number;
  connection_state?: string;
  uptime_seconds?: number;
  health?: TelemetryHealth;
  warnings?: string[];
}

export interface TelemetryHealth {
  latency_ms: number;
  packet_loss_percent: number;
  telemetry_rate_hz: number;
  packets_received: number;
  packets_lost: number;
  warnings: string[];
  critical_errors: string[];
}

export interface TelemetryPacket {
  drone_id: string;
  timestamp: number;
  latitude: number;
  longitude: number;
  absolute_altitude: number;
  relative_altitude: number;
  ground_speed: number;
  air_speed: number;
  heading: number;
  battery_voltage: number;
  battery_percent: number;
  flight_mode: string;
  armed: boolean;
  gps_fix: number;
  satellite_count: number;
  signal_strength: number;
  roll: number;
  pitch: number;
  yaw: number;
  climb_rate: number;
  mission_progress: number;
  remaining_distance: number;
  remaining_time: number;
  cpu_temperature: number;
  controller_status: string;
}

export interface Waypoint {
  latitude: number;
  longitude: number;
  altitude_m: number;
  speed_m_s: number;
  heading_deg: number;
  hover_time_s: number;
  camera_trigger: boolean;
  inspection_zone: string;
  acceptance_radius_m: number;
}

export interface MissionPlan {
  id: string;
  name: string;
  waypoints: Waypoint[];
  drone_id: string;
  return_to_launch: boolean;
  rtl_altitude_m: number;
  emergency_landing_enabled: boolean;
  geofence_radius_m: number;
  max_altitude_m: number;
  pre_flight_checks: Record<string, boolean>;
  tower_id: string;
}

export interface MissionStatus {
  mission_id: string;
  state: string;
  current_waypoint: number;
  total_waypoints: number;
  progress_percent: number;
  remaining_distance_m: number;
  remaining_time_s: number;
  elapsed_time_s: number;
  errors: string[];
}

export interface PreFlightCheckResult {
  passed: boolean;
  gps_lock: boolean;
  battery_ok: boolean;
  compass_ok: boolean;
  weather_ok: boolean;
  geofence_valid: boolean;
  rtl_valid: boolean;
  mission_valid: boolean;
  errors: string[];
}

export interface CameraCaptureResult {
  image_id: string;
  file_path: string;
  timestamp: string;
  latitude: number;
  longitude: number;
  altitude: number;
  heading: number;
  file_size_bytes: number;
}

export type DroneAction = "arm" | "disarm" | "takeoff" | "land" | "rtl" | "hold" | "emergency_stop";
