"""Camera & media pipeline configuration."""

from pydantic import BaseModel, Field


class CameraSettings(BaseModel):
    media_storage_path: str = Field(default="data/media", description="Root media storage directory")
    thumbnail_size: tuple[int, int] = Field(default=(320, 240), description="Thumbnail dimensions")
    allowed_image_formats: list[str] = Field(default=["jpg", "jpeg", "png", "tiff", "bmp"])
    allowed_video_formats: list[str] = Field(default=["mp4", "mov", "avi", "mkv"])
    max_upload_size_mb: int = Field(default=200, ge=1, le=1000)
    max_burst_count: int = Field(default=10, ge=1, le=50)
    burst_interval_ms: int = Field(default=200, ge=50, le=2000)
    auto_capture_interval_s: float = Field(default=5.0, ge=0.5, le=60.0)
    default_resolution_width: int = Field(default=3840, ge=640, le=7680)
    default_resolution_height: int = Field(default=2160, ge=480, le=4320)
    default_frame_rate: int = Field(default=30, ge=1, le=120)
    video_segment_duration_s: int = Field(default=300, ge=10, le=3600)
    checksum_algorithm: str = Field(default="sha256")
    thumbnail_quality: int = Field(default=85, ge=1, le=100)
    retention_days_photos: int = Field(default=365, ge=1, le=3650)
    retention_days_videos: int = Field(default=730, ge=1, le=3650)
    upload_retry_attempts: int = Field(default=3, ge=0, le=10)
    upload_retry_delay_s: float = Field(default=2.0, ge=0.5, le=60.0)
    camera_discovery_timeout_s: float = Field(default=5.0, ge=1.0, le=30.0)
    camera_health_check_interval_s: float = Field(default=10.0, ge=1.0, le=60.0)
    mavsdk_camera_enabled: bool = Field(default=True)
    simulated_camera_enabled: bool = Field(default=True)
    storage_quota_gb: int = Field(default=50, ge=1, le=10000)


camera_settings = CameraSettings()
