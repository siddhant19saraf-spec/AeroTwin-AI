"""Camera and media ORM models."""

from datetime import datetime

from sqlalchemy import JSON, BigInteger, Boolean, DateTime, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDMixin


class Media(Base, UUIDMixin, TimestampMixin):
    """Captured media item (image or video)."""
    filename: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    original_filename: Mapped[str] = mapped_column(String(500), nullable=False)
    file_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    thumbnail_path: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    media_type: Mapped[str] = mapped_column(String(10), nullable=False, default="image")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="capturing")
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, default=0)
    checksum: Mapped[str | None] = mapped_column(String(128), nullable=True)
    checksum_algorithm: Mapped[str] = mapped_column(String(20), default="sha256")
    width: Mapped[int] = mapped_column(Integer, default=0)
    height: Mapped[int] = mapped_column(Integer, default=0)
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    format: Mapped[str] = mapped_column(String(10), default="jpg")
    mission_id: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    mission_folder: Mapped[str | None] = mapped_column(String(255), nullable=True)
    drone_id: Mapped[str] = mapped_column(String(100), nullable=False, default="default")
    camera_id: Mapped[str] = mapped_column(String(100), nullable=False, default="default")
    capture_mode: Mapped[str] = mapped_column(String(20), default="manual")
    waypoint_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    latitude: Mapped[float] = mapped_column(Float, default=0.0)
    longitude: Mapped[float] = mapped_column(Float, default=0.0)
    altitude: Mapped[float] = mapped_column(Float, default=0.0)
    relative_altitude: Mapped[float] = mapped_column(Float, default=0.0)
    heading: Mapped[float] = mapped_column(Float, default=0.0)
    pitch: Mapped[float] = mapped_column(Float, default=0.0)
    roll: Mapped[float] = mapped_column(Float, default=0.0)
    yaw: Mapped[float] = mapped_column(Float, default=0.0)
    ground_speed: Mapped[float] = mapped_column(Float, default=0.0)
    gps_fix: Mapped[int] = mapped_column(Integer, default=0)
    satellite_count: Mapped[int] = mapped_column(Integer, default=0)
    battery_percent: Mapped[float] = mapped_column(Float, default=0.0)
    flight_mode: Mapped[str] = mapped_column(String(50), default="unknown")
    weather_temperature: Mapped[float | None] = mapped_column(Float, nullable=True)
    weather_humidity: Mapped[float | None] = mapped_column(Float, nullable=True)
    weather_wind_speed: Mapped[float | None] = mapped_column(Float, nullable=True)
    weather_condition: Mapped[str | None] = mapped_column(String(100), nullable=True)
    tags: Mapped[list | None] = mapped_column(JSON, nullable=True)
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    captured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    uploaded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    retention_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class CameraConfig(Base, UUIDMixin, TimestampMixin):
    """Persistent camera configuration."""
    name: Mapped[str] = mapped_column(String(255), nullable=False, default="Default Camera")
    drone_id: Mapped[str] = mapped_column(String(100), nullable=False, default="default")
    resolution_width: Mapped[int] = mapped_column(Integer, default=3840)
    resolution_height: Mapped[int] = mapped_column(Integer, default=2160)
    frame_rate: Mapped[int] = mapped_column(Integer, default=30)
    exposure_mode: Mapped[str] = mapped_column(String(50), default="auto")
    white_balance: Mapped[str] = mapped_column(String(50), default="auto")
    iso: Mapped[int] = mapped_column(Integer, default=100)
    quality: Mapped[str] = mapped_column(String(20), default="high")
    format: Mapped[str] = mapped_column(String(10), default="jpg")
    burst_count: Mapped[int] = mapped_column(Integer, default=5)
    auto_capture_interval_s: Mapped[float] = mapped_column(Float, default=5.0)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
