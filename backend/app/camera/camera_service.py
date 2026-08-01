"""Camera discovery, status, settings, health, and connection monitoring."""

import asyncio
import time
from typing import Any

import structlog

from app.camera.config import camera_settings
from app.camera.models import (
    CameraEvent,
    CameraHealth,
    CameraInfo,
    CameraSettingsModel,
    CameraStatus,
    StorageUsage,
)
from app.drone.manager import get_drone_manager

logger = structlog.get_logger(__name__)


class CameraService:
    """Enterprise camera service — discovery, lifecycle, health, settings."""

    def __init__(self):
        self._cameras: dict[str, CameraInfo] = {}
        self._settings: dict[str, CameraSettingsModel] = {}
        self._camera_health: dict[str, CameraHealth] = {}
        self._events: list[CameraEvent] = []
        self._max_events = 500
        self._capture_count = 0
        self._failed_count = 0
        self._start_time = time.time()
        self._listeners: list = []
        self._health_task: asyncio.Task | None = None
        self._initialized = False

    async def initialize(self) -> bool:
        if self._initialized:
            return True
        camera_info = CameraInfo(
            id="default",
            name="Simulated Camera",
            model="AeroTwin Camera v1",
            status=CameraStatus.CONNECTED,
            connected=True,
            firmware_version="2.1.0",
            battery_level=85.0,
            storage_remaining_mb=32000.0,
            temperature_c=32.0,
        )
        self._cameras["default"] = camera_info
        self._settings["default"] = CameraSettingsModel()
        self._camera_health["default"] = CameraHealth(
            camera_id="default",
            status=CameraStatus.CONNECTED,
            connected=True,
            temperature_c=32.0,
            battery_level=85.0,
            storage_remaining_mb=32000.0,
        )
        self._health_task = asyncio.create_task(self._health_monitor_loop())
        self._initialized = True
        logger.info("camera_service_initialized")
        return True

    async def shutdown(self):
        if self._health_task:
            self._health_task.cancel()
            try:
                await self._health_task
            except asyncio.CancelledError:
                pass
        logger.info("camera_service_shutdown")

    async def _health_monitor_loop(self):
        while True:
            try:
                await asyncio.sleep(camera_settings.camera_health_check_interval_s)
                self._update_camera_health("default")
                await self._notify_camera_health("default")
            except asyncio.CancelledError:
                break
            except Exception:
                logger.exception("camera_health_monitor_error")

    def _update_camera_health(self, camera_id: str):
        health = self._camera_health.get(camera_id)
        if not health:
            return
        health.uptime_seconds = time.time() - self._start_time
        health.total_captures = self._capture_count
        health.failed_captures = self._failed_count
        cam = self._cameras.get(camera_id)
        if cam:
            health.status = cam.status
            health.connected = cam.connected

    async def discover_cameras(self) -> list[CameraInfo]:
        """Discover available cameras (simulated + MAVSDK)."""
        discovered = []
        if camera_settings.simulated_camera_enabled:
            cam = CameraInfo(
                id="default",
                name="Simulated Camera",
                model="AeroTwin Camera v1",
                status=CameraStatus.CONNECTED,
                connected=True,
                firmware_version="2.1.0",
            )
            self._cameras["default"] = cam
            discovered.append(cam)
        if camera_settings.mavsdk_camera_enabled:
            drone = get_drone_manager().get_drone()
            if drone and hasattr(drone, '_mavsdk_available') and drone._mavsdk_available:
                try:
                    discovered.append(CameraInfo(
                        id="mavsdk",
                        name="MAVSDK Camera",
                        status=CameraStatus.CONNECTED,
                        connected=True,
                    ))
                except Exception:
                    pass
        logger.info("camera_discovery_complete", count=len(discovered))
        return discovered

    def get_camera(self, camera_id: str = "default") -> CameraInfo | None:
        return self._cameras.get(camera_id)

    def get_all_cameras(self) -> list[CameraInfo]:
        return list(self._cameras.values())

    def get_camera_settings(self, camera_id: str = "default") -> CameraSettingsModel | None:
        return self._settings.get(camera_id)

    def update_camera_settings(self, camera_id: str, settings: CameraSettingsModel) -> bool:
        self._settings[camera_id] = settings
        cam = self._cameras.get(camera_id)
        if cam:
            cam.resolution_width = settings.resolution_width
            cam.resolution_height = settings.resolution_height
            cam.frame_rate = settings.frame_rate
        self._add_event(CameraEvent(
            camera_id=camera_id,
            event_type="camera.settings_updated",
            details=settings.model_dump(mode="json"),
        ))
        logger.info("camera_settings_updated", camera_id=camera_id)
        return True

    def get_camera_health(self, camera_id: str = "default") -> CameraHealth:
        health = self._camera_health.get(camera_id)
        if not health:
            health = CameraHealth(camera_id=camera_id)
            self._camera_health[camera_id] = health
        return health

    def get_storage_usage(self) -> StorageUsage:
        return StorageUsage(
            total_bytes=500 * 1024 * 1024 * 1024,
            used_bytes=self._capture_count * 5 * 1024 * 1024,
            free_bytes=32000 * 1024 * 1024,
            image_count=self._capture_count,
            video_count=0,
            total_media_count=self._capture_count,
            quota_bytes=camera_settings.storage_quota_gb * 1024 * 1024 * 1024,
            quota_percent=min(100.0, (self._capture_count * 5 * 1024 * 1024) / (camera_settings.storage_quota_gb * 1024 * 1024 * 1024) * 100),
        )

    def increment_capture(self, success: bool = True):
        self._capture_count += 1
        if not success:
            self._failed_count += 1

    def on_event(self, callback):
        self._listeners.append(callback)

    async def _notify(self, event_type: str, data: Any):
        for cb in self._listeners:
            try:
                await cb(event_type, data)
            except Exception:
                pass

    async def _notify_camera_health(self, camera_id: str):
        health = self.get_camera_health(camera_id)
        await self._notify("camera.health", health.model_dump(mode="json"))

    def get_events(self, limit: int = 100) -> list[CameraEvent]:
        return self._events[-limit:]

    def _add_event(self, event: CameraEvent):
        self._events.append(event)
        if len(self._events) > self._max_events:
            self._events = self._events[-self._max_events:]


_camera_service: CameraService | None = None


def get_camera_service() -> CameraService:
    global _camera_service
    if _camera_service is None:
        _camera_service = CameraService()
    return _camera_service
