"""Telemetry streaming service — broadcasts drone telemetry via WebSocket.

Enterprise telemetry service with:
- WebSocket broadcast to drone-specific and global rooms
- Status change broadcast (connection state, health)
- Telemetry persistence to database (batched)
- Telemetry rate / health monitoring broadcast
"""

import asyncio

import structlog

from app.drone.config import drone_settings
from app.drone.manager import get_drone_manager
from app.drone.models import DroneInfo, TelemetryPacket
from app.realtime.models import WSMessage
from app.realtime.websocket_manager import get_ws_manager

logger = structlog.get_logger(__name__)


class TelemetryStreamer:
    """Bridges drone telemetry to WebSocket broadcast."""

    def __init__(self):
        self._active = False
        self._task: asyncio.Task | None = None
        self._persist_task: asyncio.Task | None = None
        self._latest_packet: TelemetryPacket | None = None
        self._latest_info: DroneInfo | None = None
        self._telemetry_buffer: list[TelemetryPacket] = []
        self._packet_counter = 0

    async def start(self):
        if self._active:
            return
        self._active = True
        manager = get_drone_manager()
        manager.on_telemetry(self._handle_telemetry)
        manager.on_status_change(self._handle_status_change)
        if drone_settings.telemetry_persistence_enabled:
            self._persist_task = asyncio.create_task(self._persist_loop())
        logger.info("telemetry_streamer_started")

    async def stop(self):
        self._active = False
        if self._task and not self._task.done():
            self._task.cancel()
        if self._persist_task and not self._persist_task.done():
            self._persist_task.cancel()

    async def _handle_telemetry(self, packet: TelemetryPacket):
        self._latest_packet = packet
        self._packet_counter += 1
        ws_manager = get_ws_manager()
        payload = packet.model_dump(mode="json")
        msg = WSMessage(
            type="drone.telemetry",
            data=payload,
            room=f"drone:{packet.drone_id}",
        )
        await ws_manager.broadcast_to_room(f"drone:{packet.drone_id}", msg, coalesce=True)
        await ws_manager.broadcast_to_room("drones", msg, coalesce=True)

        if drone_settings.telemetry_persistence_enabled:
            self._telemetry_buffer.append(packet)

    async def _handle_status_change(self, info: DroneInfo):
        self._latest_info = info
        ws_manager = get_ws_manager()
        payload = info.model_dump(mode="json")
        msg = WSMessage(
            type="drone.status",
            data=payload,
            room=f"drone:{info.id}",
        )
        await ws_manager.broadcast_to_room(f"drone:{info.id}", msg, coalesce=True)
        await ws_manager.broadcast_to_room("drones", msg, coalesce=True)

    async def _persist_loop(self):
        """Periodically flush telemetry buffer to database."""
        from app.database import async_session_factory
        from app.models.drone import TelemetryRecord

        while self._active:
            await asyncio.sleep(2.0)
            if not self._telemetry_buffer:
                continue
            batch = self._telemetry_buffer[:drone_settings.max_telemetry_batch_size]
            self._telemetry_buffer = self._telemetry_buffer[drone_settings.max_telemetry_batch_size:]
            try:
                session = await async_session_factory()
                async with session:
                    for packet in batch:
                        record = TelemetryRecord(
                            drone_id=packet.drone_id,
                            latitude=packet.latitude,
                            longitude=packet.longitude,
                            absolute_altitude=packet.absolute_altitude,
                            relative_altitude=packet.relative_altitude,
                            ground_speed=packet.ground_speed,
                            air_speed=packet.air_speed,
                            heading=packet.heading,
                            battery_percent=packet.battery_percent,
                            battery_voltage=packet.battery_voltage,
                            flight_mode=packet.flight_mode,
                            armed=packet.armed,
                            gps_fix=packet.gps_fix,
                            satellite_count=packet.satellite_count,
                            signal_strength=packet.signal_strength,
                            mission_progress=packet.mission_progress,
                        )
                        session.add(record)
                    await session.commit()
            except Exception as e:
                logger.error("telemetry_persist_failed", error=str(e))

    def get_latest(self) -> TelemetryPacket | None:
        return self._latest_packet

    def get_latest_status(self) -> DroneInfo | None:
        return self._latest_info


_telemetry_streamer: TelemetryStreamer | None = None


def get_telemetry_streamer() -> TelemetryStreamer:
    global _telemetry_streamer
    if _telemetry_streamer is None:
        _telemetry_streamer = TelemetryStreamer()
    return _telemetry_streamer
