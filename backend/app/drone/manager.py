"""Central drone connection manager — singleton managing all drone instances.

Enterprise-grade drone manager with:
- Auto-discovery of drones on local network
- Connection history tracking
- Reconnection orchestration
- Health status aggregation
- Structured logging
"""

import asyncio

import structlog

from app.drone.config import drone_settings
from app.drone.mavsdk_service import MAVSDKService
from app.drone.models import (
    ConnectionEvent,
    ConnectionState,
    DroneInfo,
    TelemetryHealth,
    TelemetryPacket,
)

logger = structlog.get_logger(__name__)


class DroneManager:
    """Singleton drone manager. Supports multiple drone instances for fleet ops."""

    def __init__(self):
        self._drones: dict[str, MAVSDKService] = {}
        self._telemetry_broadcasters: list = []
        self._status_broadcasters: list = []
        self._connection_history: list[ConnectionEvent] = []
        self._max_history = 1000
        self._initialized = False

    async def initialize(self) -> bool:
        if self._initialized:
            return True
        service = MAVSDKService()
        await service.initialize()
        self._drones["default"] = service
        service.on_telemetry(self._broadcast_telemetry)
        service.on_status_change(self._broadcast_status)
        self._initialized = True
        logger.info("drone_manager_initialized")
        return True

    async def connect(self, drone_id: str = "default", connection_string: str | None = None) -> bool:
        service = self._drones.get(drone_id)
        if not service:
            service = MAVSDKService()
            await service.initialize()
            self._drones[drone_id] = service
            service.on_telemetry(self._broadcast_telemetry)
            service.on_status_change(self._broadcast_status)
        success = await service.connect(connection_string)
        event_type = "drone.connected" if success else "drone.connect_failed"
        self._add_history(ConnectionEvent(
            drone_id=drone_id,
            event_type=event_type,
            details={"connection_string": connection_string, "success": success},
        ))
        logger.info("manager_connect_result", drone_id=drone_id, success=success)
        return success

    async def disconnect(self, drone_id: str = "default"):
        service = self._drones.get(drone_id)
        if service:
            await service.disconnect()
            self._add_history(ConnectionEvent(
                drone_id=drone_id,
                event_type="drone.disconnected",
                details={},
            ))
            logger.info("manager_disconnect", drone_id=drone_id)

    async def disconnect_all(self):
        for drone_id in list(self._drones.keys()):
            await self.disconnect(drone_id)

    async def reconnect(self, drone_id: str = "default") -> bool:
        service = self._drones.get(drone_id)
        if not service:
            logger.warning("reconnect_no_service", drone_id=drone_id)
            return False
        state = service.get_connection_state()
        if state == ConnectionState.CONNECTED:
            logger.info("reconnect_already_connected", drone_id=drone_id)
            return True
        if state == ConnectionState.RECONNECTING:
            logger.info("reconnect_already_in_progress", drone_id=drone_id)
            return False
        if state == ConnectionState.LOST or state == ConnectionState.DISCONNECTED:
            logger.info("reconnect_manual_trigger", drone_id=drone_id)
            return await self.connect(drone_id)
        return False

    async def discover(self, timeout: float = 3.0) -> list[dict]:
        """Discover available drones on the local network.

        Checks common MAVLink UDP and TCP ports in parallel (Phase D15:
        previously sequential — worst case was 4x the probe timeout).
        Returns list of discovered drone info dicts.
        """
        common_ports = [14540, 14550, 14580, 18570]
        timeout = timeout or drone_settings.discovery_timeout

        async def probe(port: int) -> dict | None:
            test_service = MAVSDKService()
            await test_service.initialize()
            conn_str = f"udp://:{port}"
            try:
                success = await asyncio.wait_for(
                    test_service.connect(conn_str),
                    timeout=timeout,
                )
                if success:
                    info = test_service.get_drone_info()
                    await test_service.disconnect()
                    return {
                        "port": port,
                        "connection_string": conn_str,
                        "autopilot": info.autopilot,
                        "model": info.model,
                    }
            except (TimeoutError, Exception):
                pass
            return None

        results = await asyncio.gather(*(probe(p) for p in common_ports))
        discovered = [r for r in results if r is not None]

        if not discovered:
            logger.info("discovery_no_drones_found", ports=common_ports)
        else:
            logger.info("discovery_drones_found", count=len(discovered), drones=discovered)
        return discovered

    def get_drone(self, drone_id: str = "default") -> MAVSDKService | None:
        return self._drones.get(drone_id)

    def get_telemetry(self, drone_id: str = "default") -> TelemetryPacket:
        service = self._drones.get(drone_id)
        if service:
            return service.get_telemetry()
        return TelemetryPacket(drone_id=drone_id)

    def get_drone_info(self, drone_id: str = "default") -> DroneInfo:
        service = self._drones.get(drone_id)
        if service:
            info = service.get_drone_info()
            info.connection_quality = self._compute_connection_quality(drone_id)
            return info
        return DroneInfo(id=drone_id)

    def get_health(self, drone_id: str = "default") -> TelemetryHealth:
        service = self._drones.get(drone_id)
        if service:
            return service.get_health()
        return TelemetryHealth()

    def get_connection_state(self, drone_id: str = "default") -> ConnectionState:
        service = self._drones.get(drone_id)
        if service:
            return service.get_connection_state()
        return ConnectionState.DISCONNECTED

    def get_connected_drones(self) -> list[str]:
        return [did for did, s in self._drones.items() if s.is_connected()]

    def get_connection_history(self, limit: int = 100) -> list[ConnectionEvent]:
        return self._connection_history[-limit:]

    def _compute_connection_quality(self, drone_id: str) -> float:
        service = self._drones.get(drone_id)
        if not service:
            return 0.0
        health = service.get_health()
        score = 100.0
        score -= health.packet_loss_percent
        batt = service.get_telemetry().battery_percent
        if batt is not None and batt < drone_settings.critical_battery_threshold:
            score -= 30
        elif batt is not None and batt < drone_settings.low_battery_threshold:
            score -= 10
        if service.get_telemetry().gps_fix is not None and service.get_telemetry().gps_fix < 3:
            score -= 15
        return max(0, min(100, score))

    def on_telemetry(self, callback):
        self._telemetry_broadcasters.append(callback)

    def on_status_change(self, callback):
        self._status_broadcasters.append(callback)

    async def _broadcast_telemetry(self, packet: TelemetryPacket):
        for cb in self._telemetry_broadcasters:
            try:
                await cb(packet)
            except Exception:
                pass

    async def _broadcast_status(self, info: DroneInfo):
        for cb in self._status_broadcasters:
            try:
                await cb(info)
            except Exception:
                pass

    def _add_history(self, event: ConnectionEvent):
        self._connection_history.append(event)
        if len(self._connection_history) > self._max_history:
            self._connection_history = self._connection_history[-self._max_history:]

    @property
    def is_connected(self) -> bool:
        return any(s.is_connected() for s in self._drones.values())

    @property
    def drone_count(self) -> int:
        return len(self._drones)


_manager: DroneManager | None = None


def get_drone_manager() -> DroneManager:
    global _manager
    if _manager is None:
        _manager = DroneManager()
    return _manager
