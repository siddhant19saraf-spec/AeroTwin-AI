"""Pydantic models for the Camera & Media Pipeline."""

from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class CameraStatus(str, Enum):
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    ERROR = "error"
    CAPTURING = "capturing"
    RECORDING = "recording"


class CaptureMode(str, Enum):
    MANUAL = "manual"
    AUTO = "auto"
    BURST = "burst"
    WAYPOINT = "waypoint"
    TIME_BASED = "time_based"
    EMERGENCY = "emergency"


class MediaType(str, Enum):
    IMAGE = "image"
    VIDEO = "video"


class MediaStatus(str, Enum):
    CAPTURING = "capturing"
    CAPTURED = "captured"
    UPLOADING = "uploading"
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"
    DELETED = "deleted"


class CameraInfo(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str = "Simulated Camera"
    model: str | None = None
    status: CameraStatus = CameraStatus.DISCONNECTED
    connected: bool = False
    resolution_width: int = 3840
    resolution_height: int = 2160
    frame_rate: int = 30
    is_recording: bool = False
    battery_level: float | None = None
    storage_remaining_mb: float | None = None
    temperature_c: float | None = None
    firmware_version: str | None = None
    supported_resolutions: list[dict[str, int]] = Field(default_factory=lambda: [
        {"width": 1920, "height": 1080},
        {"width": 3840, "height": 2160},
        {"width": 4096, "height": 2160},
    ])
    supported_frame_rates: list[int] = Field(default_factory=lambda: [24, 30, 60])
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class CameraSettingsModel(BaseModel):
    resolution_width: int = 3840
    resolution_height: int = 2160
    frame_rate: int = 30
    exposure_mode: str = "auto"
    white_balance: str = "auto"
    iso: int = 100
    shutter_speed: str = "1/1000"
    aperture: str = "f/2.8"
    quality: str = "high"
    format: str = "jpg"


class MediaMetadata(BaseModel):
    timestamp: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    mission_id: str | None = None
    waypoint_id: str | None = None
    waypoint_index: int | None = None
    latitude: float = 0.0
    longitude: float = 0.0
    altitude: float = 0.0
    relative_altitude: float = 0.0
    heading: float = 0.0
    pitch: float = 0.0
    roll: float = 0.0
    yaw: float = 0.0
    ground_speed: float = 0.0
    drone_id: str = "default"
    camera_id: str = "default"
    capture_mode: CaptureMode = CaptureMode.MANUAL
    gps_fix: int = 0
    satellite_count: int = 0
    battery_percent: float = 0.0
    flight_mode: str = "unknown"
    weather_temperature_c: float | None = None
    weather_humidity_percent: float | None = None
    weather_wind_speed_ms: float | None = None
    weather_condition: str | None = None


class MediaInfo(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    media_type: MediaType = MediaType.IMAGE
    status: MediaStatus = MediaStatus.CAPTURING
    filename: str = ""
    original_filename: str = ""
    file_path: str = ""
    thumbnail_path: str | None = None
    file_size_bytes: int = 0
    checksum: str | None = None
    checksum_algorithm: str = "sha256"
    width: int = 0
    height: int = 0
    duration_seconds: float | None = None
    format: str = "jpg"
    metadata: MediaMetadata = Field(default_factory=MediaMetadata)
    tags: list[str] = Field(default_factory=list)
    mission_folder: str | None = None
    created_at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())


class CaptureRequest(BaseModel):
    mode: CaptureMode = CaptureMode.MANUAL
    mission_id: str | None = None
    waypoint_index: int | None = None
    burst_count: int = 5
    interval_s: float = 5.0


class CaptureResult(BaseModel):
    success: bool
    media_id: str | None = None
    media: MediaInfo | None = None
    error: str | None = None


class MediaUploadRequest(BaseModel):
    media_id: str
    mission_id: str | None = None


class MediaUploadResult(BaseModel):
    success: bool
    media_id: str
    file_path: str
    thumbnail_path: str | None = None
    file_size_bytes: int
    checksum: str | None = None
    error: str | None = None


class MediaFilterParams(BaseModel):
    media_type: MediaType | None = None
    mission_id: str | None = None
    drone_id: str | None = None
    capture_mode: CaptureMode | None = None
    status: MediaStatus | None = None
    date_from: str | None = None
    date_to: str | None = None
    search: str | None = None
    tags: list[str] | None = None
    page: int = 1
    page_size: int = 50
    sort_by: str = "created_at"
    sort_order: str = "desc"


class MediaListResponse(BaseModel):
    items: list[MediaInfo]
    total: int
    page: int
    page_size: int
    total_pages: int


class MediaMissionFolder(BaseModel):
    mission_id: str
    mission_name: str
    media_count: int
    total_size_bytes: int
    first_captured_at: str | None = None
    last_captured_at: str | None = None
    thumbnail_paths: list[str] = Field(default_factory=list)


class StorageUsage(BaseModel):
    total_bytes: int = 0
    used_bytes: int = 0
    free_bytes: int = 0
    image_count: int = 0
    video_count: int = 0
    total_media_count: int = 0
    quota_bytes: int = 0
    quota_percent: float = 0.0


class CameraHealth(BaseModel):
    camera_id: str = "default"
    status: CameraStatus = CameraStatus.DISCONNECTED
    connected: bool = False
    temperature_c: float | None = None
    battery_level: float | None = None
    storage_remaining_mb: float | None = None
    uptime_seconds: float = 0.0
    total_captures: int = 0
    failed_captures: int = 0
    last_error: str | None = None
    last_capture_at: str | None = None
    warnings: list[str] = Field(default_factory=list)


class CameraEvent(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    camera_id: str = "default"
    event_type: str
    timestamp: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    details: dict[str, Any] = Field(default_factory=dict)
