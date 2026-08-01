export type CameraStatus = "disconnected" | "connecting" | "connected" | "error" | "capturing" | "recording";

export type CaptureMode = "manual" | "auto" | "burst" | "waypoint" | "time_based" | "emergency";

export type MediaType = "image" | "video";

export type MediaStatus = "capturing" | "captured" | "uploading" | "uploaded" | "processing" | "ready" | "failed" | "deleted";

export interface CameraInfo {
  id: string;
  name: string;
  model: string | null;
  status: CameraStatus;
  connected: boolean;
  resolution_width: number;
  resolution_height: number;
  frame_rate: number;
  is_recording: boolean;
  battery_level: number | null;
  storage_remaining_mb: number | null;
  temperature_c: number | null;
  firmware_version: string | null;
  supported_resolutions: { width: number; height: number }[];
  supported_frame_rates: number[];
  errors: string[];
  warnings: string[];
}

export interface CameraSettings {
  resolution_width: number;
  resolution_height: number;
  frame_rate: number;
  exposure_mode: string;
  white_balance: string;
  iso: number;
  shutter_speed: string;
  aperture: string;
  quality: string;
  format: string;
}

export interface MediaMetadata {
  timestamp: string;
  mission_id: string | null;
  waypoint_id: string | null;
  waypoint_index: number | null;
  latitude: number;
  longitude: number;
  altitude: number;
  relative_altitude: number;
  heading: number;
  pitch: number;
  roll: number;
  yaw: number;
  ground_speed: number;
  drone_id: string;
  camera_id: string;
  capture_mode: CaptureMode;
  gps_fix: number;
  satellite_count: number;
  battery_percent: number;
  flight_mode: string;
  weather_temperature_c: number | null;
  weather_humidity_percent: number | null;
  weather_wind_speed_ms: number | null;
  weather_condition: string | null;
}

export interface MediaInfo {
  id: string;
  media_type: MediaType;
  status: MediaStatus;
  filename: string;
  original_filename: string;
  file_path: string;
  thumbnail_path: string | null;
  file_size_bytes: number;
  checksum: string | null;
  checksum_algorithm: string;
  width: number;
  height: number;
  duration_seconds: number | null;
  format: string;
  metadata: MediaMetadata;
  tags: string[];
  mission_folder: string | null;
  created_at: string;
  updated_at: string;
}

export interface CaptureResult {
  success: boolean;
  media_id: string | null;
  media: MediaInfo | null;
  error: string | null;
}

export interface CameraHealth {
  camera_id: string;
  status: CameraStatus;
  connected: boolean;
  temperature_c: number | null;
  battery_level: number | null;
  storage_remaining_mb: number | null;
  uptime_seconds: number;
  total_captures: number;
  failed_captures: number;
  last_error: string | null;
  last_capture_at: string | null;
  warnings: string[];
}

export interface StorageUsage {
  total_bytes: number;
  used_bytes: number;
  free_bytes: number;
  image_count: number;
  video_count: number;
  total_media_count: number;
  quota_bytes: number;
  quota_percent: number;
}

export interface MediaMissionFolder {
  mission_id: string;
  mission_name: string;
  media_count: number;
  total_size_bytes: number;
  first_captured_at: string | null;
  last_captured_at: string | null;
  thumbnail_paths: string[];
}

export interface MediaListResponse {
  items: MediaInfo[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface CaptureRequest {
  mode: CaptureMode;
  mission_id?: string;
  waypoint_index?: number;
  burst_count?: number;
  interval_s?: number;
}
