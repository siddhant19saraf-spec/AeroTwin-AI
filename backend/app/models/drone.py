"""Drone and flight ORM models."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDMixin


class Drone(Base, UUIDMixin, TimestampMixin):
    """Registered drone hardware or simulated instance."""

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    drone_type: Mapped[str] = mapped_column(String(50), nullable=False)
    autopilot: Mapped[str] = mapped_column(String(50), nullable=False, default="px4")
    connection_string: Mapped[str] = mapped_column(String(500), nullable=True)
    uuid: Mapped[str | None] = mapped_column(String(100), nullable=True, unique=True)
    model: Mapped[str | None] = mapped_column(String(255), nullable=True)
    firmware_version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=False)
    is_connected: Mapped[bool] = mapped_column(Boolean, default=False)
    last_heartbeat_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_by: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)


class TelemetryRecord(Base, UUIDMixin, TimestampMixin):
    """Stored telemetry snapshot from a drone."""

    drone_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("drones.id"), nullable=False, index=True)
    mission_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("missions.id"), nullable=True, index=True)
    latitude: Mapped[float] = mapped_column(Float, default=0.0)
    longitude: Mapped[float] = mapped_column(Float, default=0.0)
    absolute_altitude: Mapped[float] = mapped_column(Float, default=0.0)
    relative_altitude: Mapped[float] = mapped_column(Float, default=0.0)
    ground_speed: Mapped[float] = mapped_column(Float, default=0.0)
    air_speed: Mapped[float] = mapped_column(Float, default=0.0)
    heading: Mapped[float] = mapped_column(Float, default=0.0)
    battery_percent: Mapped[float] = mapped_column(Float, default=0.0)
    battery_voltage: Mapped[float] = mapped_column(Float, default=0.0)
    flight_mode: Mapped[str] = mapped_column(String(50), default="")
    armed: Mapped[bool] = mapped_column(Boolean, default=False)
    gps_fix: Mapped[int] = mapped_column(Integer, default=0)
    satellite_count: Mapped[int] = mapped_column(Integer, default=0)
    signal_strength: Mapped[float] = mapped_column(Float, default=0.0)
    mission_progress: Mapped[float] = mapped_column(Float, default=0.0)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)


class FlightLog(Base, UUIDMixin, TimestampMixin):
    """Complete flight log for a mission."""

    drone_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("drones.id"), nullable=False, index=True)
    mission_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("missions.id"), nullable=False, index=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="pending")
    waypoints_executed: Mapped[int] = mapped_column(Integer, default=0)
    total_waypoints: Mapped[int] = mapped_column(Integer, default=0)
    distance_flown_m: Mapped[float] = mapped_column(Float, default=0.0)
    max_altitude_m: Mapped[float] = mapped_column(Float, default=0.0)
    avg_speed_m_s: Mapped[float] = mapped_column(Float, default=0.0)
    battery_start: Mapped[float] = mapped_column(Float, default=0.0)
    battery_end: Mapped[float] = mapped_column(Float, default=0.0)
    errors: Mapped[list | None] = mapped_column(JSON, nullable=True)
    log_data: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class DroneImage(Base, UUIDMixin, TimestampMixin):
    """Image captured by drone camera during mission."""

    mission_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("missions.id"), nullable=False, index=True)
    drone_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("drones.id"), nullable=False)
    file_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    thumbnail_path: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    latitude: Mapped[float] = mapped_column(Float, default=0.0)
    longitude: Mapped[float] = mapped_column(Float, default=0.0)
    altitude: Mapped[float] = mapped_column(Float, default=0.0)
    heading: Mapped[float] = mapped_column(Float, default=0.0)
    file_size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    triggered_by: Mapped[str] = mapped_column(String(50), default="manual")
    waypoint_index: Mapped[int] = mapped_column(Integer, default=0)
    defect_label: Mapped[str | None] = mapped_column(String(255), nullable=True)
    confidence_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    ai_processed: Mapped[bool] = mapped_column(Boolean, default=False)
    ai_processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ConnectionHistory(Base, UUIDMixin, TimestampMixin):
    """Audit trail of drone connection events."""

    drone_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    details: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)


class DroneStatusRecord(Base, UUIDMixin, TimestampMixin):
    """Periodic drone status snapshot for dashboard."""

    drone_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    connection_state: Mapped[str] = mapped_column(String(20), default="disconnected")
    battery_percent: Mapped[float] = mapped_column(Float, default=0.0)
    gps_fix: Mapped[int] = mapped_column(Integer, default=0)
    satellite_count: Mapped[int] = mapped_column(Integer, default=0)
    flight_mode: Mapped[str] = mapped_column(String(50), default="")
    armed: Mapped[bool] = mapped_column(Boolean, default=False)
    signal_strength: Mapped[float] = mapped_column(Float, default=0.0)
    connection_quality: Mapped[float] = mapped_column(Float, default=0.0)
    packet_loss_percent: Mapped[float] = mapped_column(Float, default=0.0)
    telemetry_rate_hz: Mapped[float] = mapped_column(Float, default=0.0)
    latency_ms: Mapped[float] = mapped_column(Float, default=0.0)
    warnings: Mapped[list | None] = mapped_column(JSON, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
