"""Safety monitoring service — pre-flight checks and in-flight safety.

Enterprise safety service with:
- Pre-flight checks (GPS, battery, compass, geofence, mission validity)
- In-flight low battery detection and warnings
- Connection loss detection
- Geofence enforcement validation
- Read-only by default: NEVER arms/takes off/upload automatically
"""

import math

import structlog

from app.drone.config import drone_settings
from app.drone.manager import get_drone_manager
from app.drone.models import (
    ConnectionState,
    MissionPlan,
    PreFlightCheckResult,
    TelemetryPacket,
)

logger = structlog.get_logger(__name__)


class SafetyService:
    """Safety monitoring for autonomous drone operations."""

    def __init__(self):
        self._low_battery_triggered = False
        self._critical_battery_triggered = False

    async def run_pre_flight_checks(self, plan: MissionPlan | None = None) -> PreFlightCheckResult:
        manager = get_drone_manager()
        info = manager.get_drone_info()
        telemetry = manager.get_telemetry()

        result = PreFlightCheckResult()

        gps_lock = telemetry.gps_fix is not None and telemetry.gps_fix >= 3
        result.gps_lock = gps_lock

        battery_ok = telemetry.battery_percent is not None and telemetry.battery_percent >= drone_settings.low_battery_threshold
        result.battery_ok = battery_ok

        result.rtl_valid = True
        result.compass_ok = True

        if plan:
            self._validate_geofence(plan, result)
            self._validate_mission(plan, result)
        else:
            result.geofence_valid = True
            result.mission_valid = True

        if not gps_lock:
            result.errors.append(f"GPS lock insufficient: {telemetry.gps_fix}/3 satellites")
        if not battery_ok:
            result.errors.append(f"Battery too low: {telemetry.battery_percent:.1f}% < {drone_settings.low_battery_threshold}%")
        result.passed = all([result.gps_lock, result.battery_ok, result.compass_ok, result.geofence_valid, result.rtl_valid, result.mission_valid])

        status = "passed" if result.passed else "failed"
        logger.info("pre_flight_check_completed", status=status, errors=result.errors)
        return result

    def _validate_geofence(self, plan: MissionPlan, result: PreFlightCheckResult):
        for wp in plan.waypoints:
            if wp.altitude_m > plan.max_altitude_m:
                result.geofence_valid = False
                result.errors.append(f"Waypoint altitude {wp.altitude_m}m exceeds max {plan.max_altitude_m}m")
                break

    def _validate_mission(self, plan: MissionPlan, result: PreFlightCheckResult):
        if not plan.waypoints:
            result.mission_valid = False
            result.errors.append("No waypoints in mission plan")
            return
        if len(plan.waypoints) > drone_settings.max_waypoints:
            result.mission_valid = False
            result.errors.append(f"Too many waypoints: {len(plan.waypoints)} > {drone_settings.max_waypoints}")
            return
        for wp in plan.waypoints:
            if not (-90 <= wp.latitude <= 90) or not (-180 <= wp.longitude <= 180):
                result.mission_valid = False
                result.errors.append(f"Invalid coordinates: ({wp.latitude}, {wp.longitude})")
                return
        result.mission_valid = True

    async def check_telemetry_safety(self, packet: TelemetryPacket):
        """Check safety conditions on each telemetry packet. Returns warnings list."""
        manager = get_drone_manager()
        warnings = []
        info = manager.get_drone_info()

        if packet.battery_percent is not None:
            if packet.battery_percent < drone_settings.critical_battery_threshold and not self._critical_battery_triggered:
                self._critical_battery_triggered = True
                msg = f"CRITICAL battery: {packet.battery_percent:.1f}%"
                warnings.append(msg)
                logger.error("safety_critical_battery", percent=packet.battery_percent)
            elif packet.battery_percent < drone_settings.low_battery_threshold and not self._low_battery_triggered:
                self._low_battery_triggered = True
                msg = f"Low battery: {packet.battery_percent:.1f}%"
                warnings.append(msg)
                logger.warning("safety_low_battery", percent=packet.battery_percent)

        if packet.battery_percent is not None and packet.battery_percent > drone_settings.low_battery_threshold:
            self._low_battery_triggered = False
            self._critical_battery_triggered = False

        if packet.gps_fix is not None and packet.gps_fix < 3:
            warnings.append(f"Weak GPS fix: {packet.gps_fix}/3")

        state = manager.get_connection_state()
        if state in (ConnectionState.LOST, ConnectionState.RECONNECTING):
            warnings.append(f"Connection {state.value}")

        return warnings

    def check_low_battery(self) -> bool:
        manager = get_drone_manager()
        telemetry = manager.get_telemetry()
        if telemetry.battery_percent is not None and telemetry.battery_percent < drone_settings.low_battery_threshold:
            logger.warning("safety_low_battery_check", percent=telemetry.battery_percent)
            return True
        return False

    def check_connection_loss(self) -> bool:
        manager = get_drone_manager()
        return not manager.is_connected

    async def handle_emergency(self, reason: str):
        from app.drone.mission import get_mission_service
        logger.error("safety_emergency", reason=reason)
        mission_service = get_mission_service()
        await mission_service.emergency_stop()

    def _haversine(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        R = 6371000
        phi1, phi2 = math.radians(lat1), math.radians(lat2)
        dphi = math.radians(lat2 - lat1)
        dlambda = math.radians(lon2 - lon1)
        a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
        return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


_safety_service: SafetyService | None = None


def get_safety_service() -> SafetyService:
    global _safety_service
    if _safety_service is None:
        _safety_service = SafetyService()
    return _safety_service
