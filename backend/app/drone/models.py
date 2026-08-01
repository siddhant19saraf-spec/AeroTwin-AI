"""Pydantic models for drone communication — types, states, events."""

from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class ConnectionState(str, Enum):
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    DISCONNECTING = "disconnecting"
    RECONNECTING = "reconnecting"
    LOST = "lost"


class DroneAction(str, Enum):
    ARM = "arm"
    DISARM = "disarm"
    TAKEOFF = "takeoff"
    LAND = "land"
    RTL = "rtl"
    HOLD = "hold"
    EMERGENCY_STOP = "emergency_stop"
    PAUSE = "pause"
    RESUME = "resume"


class TelemetryHealth(BaseModel):
    latency_ms: float = 0.0
    packet_loss_percent: float = 0.0
    telemetry_rate_hz: float = 0.0
    packets_received: int = 0
    packets_lost: int = 0
    last_packet_at: str | None = None
    warnings: list[str] = Field(default_factory=list)
    critical_errors: list[str] = Field(default_factory=list)


class ConnectionEvent(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    drone_id: str = "default"
    event_type: str
    timestamp: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    details: dict[str, Any] = Field(default_factory=dict)


class DroneConnectionRequest(BaseModel):
    connection_string: str | None = None
    drone_type: str | None = None
    autopilot: str | None = None


class DroneInfo(BaseModel):
    id: str = "default"
    uuid: str | None = None
    model: str | None = None
    firmware_version: str | None = None
    autopilot: str | None = None
    connected: bool = False
    connection_state: ConnectionState = ConnectionState.DISCONNECTED
    battery: float | None = None
    flight_mode: str | None = None
    gps_fix: int | None = None
    satellite_count: int | None = None
    armed: bool = False
    in_air: bool = False
    uptime_seconds: float = 0.0
    signal_strength: float | None = None
    connection_quality: float = 0.0
    health: TelemetryHealth = Field(default_factory=TelemetryHealth)


class TelemetryPacket(BaseModel):
    drone_id: str = "default"
    timestamp: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    latitude: float = 0.0
    longitude: float = 0.0
    absolute_altitude: float = 0.0
    relative_altitude: float = 0.0
    ground_speed: float = 0.0
    air_speed: float = 0.0
    heading: float = 0.0
    battery_voltage: float = 0.0
    battery_percent: float = 0.0
    battery_current: float = 0.0
    flight_mode: str = "unknown"
    armed: bool = False
    gps_fix: int = 0
    satellite_count: int = 0
    signal_strength: float = 0.0
    roll: float = 0.0
    pitch: float = 0.0
    yaw: float = 0.0
    climb_rate: float = 0.0
    mission_progress: float = 0.0
    remaining_distance: float = 0.0
    remaining_time: float = 0.0
    cpu_temperature: float = 0.0
    controller_status: str = "unknown"
    home_latitude: float = 0.0
    home_longitude: float = 0.0
    home_altitude: float = 0.0
    failsafe: bool = False
    flight_time_seconds: float = 0.0


class Waypoint(BaseModel):
    latitude: float
    longitude: float
    altitude_m: float = 50.0
    speed_m_s: float = 5.0
    heading_deg: float = 0.0
    hover_time_s: float = 0.0
    camera_trigger: bool = False
    inspection_zone: str | None = None
    acceptance_radius_m: float = 2.0


class MissionPlan(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str = "Mission"
    waypoints: list[Waypoint] = Field(default_factory=list)
    drone_id: str = "default"
    return_to_launch: bool = True
    rtl_altitude_m: float = 30.0
    emergency_landing_enabled: bool = True
    geofence_radius_m: float = 500.0
    max_altitude_m: float = 120.0
    pre_flight_checks: dict[str, bool] = Field(default_factory=dict)
    tower_id: str | None = None


class MissionStatus(BaseModel):
    mission_id: str = ""
    state: str = "unknown"
    current_waypoint: int = 0
    total_waypoints: int = 0
    progress_percent: float = 0.0
    remaining_distance_m: float = 0.0
    remaining_time_s: float = 0.0
    elapsed_time_s: float = 0.0
    errors: list[str] = Field(default_factory=list)


class PreFlightCheckResult(BaseModel):
    passed: bool = False
    gps_lock: bool = False
    battery_ok: bool = False
    compass_ok: bool = False
    weather_ok: bool = True
    geofence_valid: bool = True
    rtl_valid: bool = True
    mission_valid: bool = False
    errors: list[str] = Field(default_factory=list)


class CameraCaptureRequest(BaseModel):
    mission_id: str | None = None
    waypoint_index: int | None = None
    triggered_by: str | None = None


class CameraCaptureResult(BaseModel):
    image_id: str = Field(default_factory=lambda: str(uuid4()))
    file_path: str = ""
    timestamp: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    latitude: float = 0.0
    longitude: float = 0.0
    altitude: float = 0.0
    heading: float = 0.0
    file_size_bytes: int = 0


class DroneActionRequest(BaseModel):
    action: str
    params: dict[str, Any] = Field(default_factory=dict)
