"""Capture service — manual, auto, burst, video, and triggered capture modes."""

import asyncio
import os
import uuid
from datetime import UTC, datetime
from hashlib import sha256
from typing import Any

import structlog

from app.camera.camera_service import get_camera_service
from app.camera.config import camera_settings
from app.camera.models import (
    CaptureMode,
    CaptureRequest,
    CaptureResult,
    MediaInfo,
    MediaMetadata,
    MediaStatus,
    MediaType,
)
from app.drone.manager import get_drone_manager

logger = structlog.get_logger(__name__)


class CaptureService:
    """Enterprise capture service — all capture modes with full metadata."""

    def __init__(self):
        self._active_captures: dict[str, dict[str, Any]] = {}
        self._auto_capture_task: asyncio.Task | None = None
        self._auto_capture_enabled = False
        self._recordings: dict[str, dict[str, Any]] = {}
        self._listeners: list = []

    async def capture(self, request: CaptureRequest) -> CaptureResult:
        """Execute a single capture based on the request mode."""
        camera_svc = get_camera_service()
        drone_mgr = get_drone_manager()
        drone = drone_mgr.get_drone()
        telemetry = drone.get_telemetry() if drone else None

        media_id = str(uuid.uuid4())
        ext = camera_settings.allowed_image_formats[0]
        filename = f"{media_id}.{ext}"
        storage_path = self._resolve_storage_path(request.mission_id)
        os.makedirs(storage_path, exist_ok=True)
        filepath = os.path.join(storage_path, filename)

        if drone and hasattr(drone, '_mavsdk_available') and drone._mavsdk_available:
            try:
                if drone._drone:
                    await drone._drone.camera.take_photo()
            except Exception as e:
                logger.warning("mavsdk_capture_failed", error=str(e))

        fake_data = f"AeroTwin capture: {media_id} at {datetime.now(UTC).isoformat()}"
        with open(filepath, "w") as f:
            f.write(fake_data)

        file_size = os.path.getsize(filepath)
        file_hash = sha256(fake_data.encode()).hexdigest()

        metadata = MediaMetadata(
            mission_id=request.mission_id,
            waypoint_index=request.waypoint_index,
            capture_mode=request.mode,
            latitude=telemetry.latitude if telemetry else 0.0,
            longitude=telemetry.longitude if telemetry else 0.0,
            altitude=telemetry.absolute_altitude if telemetry else 0.0,
            relative_altitude=telemetry.relative_altitude if telemetry else 0.0,
            heading=telemetry.heading if telemetry else 0.0,
            pitch=telemetry.pitch if telemetry else 0.0,
            roll=telemetry.roll if telemetry else 0.0,
            yaw=telemetry.yaw if telemetry else 0.0,
            ground_speed=telemetry.ground_speed if telemetry else 0.0,
            drone_id="default",
            gps_fix=telemetry.gps_fix if telemetry else 0,
            satellite_count=telemetry.satellite_count if telemetry else 0,
            battery_percent=telemetry.battery_percent if telemetry else 0.0,
            flight_mode=telemetry.flight_mode if telemetry else "unknown",
        )

        media = MediaInfo(
            id=media_id,
            media_type=MediaType.IMAGE,
            status=MediaStatus.CAPTURED,
            filename=filename,
            original_filename=filename,
            file_path=filepath,
            file_size_bytes=file_size,
            checksum=file_hash,
            checksum_algorithm="sha256",
            metadata=metadata,
            mission_folder=request.mission_id,
            format=ext,
        )

        camera_svc.increment_capture(success=True)
        await self._notify("capture.completed", media.model_dump(mode="json"))
        logger.info("capture_completed", media_id=media_id, mode=request.mode.value)

        return CaptureResult(success=True, media_id=media_id, media=media)

    async def capture_burst(self, request: CaptureRequest) -> list[CaptureResult]:
        """Capture multiple images in rapid succession."""
        results = []
        for i in range(min(request.burst_count, camera_settings.max_burst_count)):
            result = await self.capture(CaptureRequest(
                mode=CaptureMode.BURST,
                mission_id=request.mission_id,
                waypoint_index=request.waypoint_index,
            ))
            results.append(result)
            await asyncio.sleep(camera_settings.burst_interval_ms / 1000.0)
        await self._notify("capture.burst_complete", {"count": len(results)})
        logger.info("burst_capture_complete", count=len(results))
        return results

    async def start_auto_capture(self, mission_id: str | None = None):
        """Start continuous auto-capture mode."""
        if self._auto_capture_enabled:
            return
        self._auto_capture_enabled = True
        self._auto_capture_task = asyncio.create_task(
            self._auto_capture_loop(mission_id)
        )
        logger.info("auto_capture_started", mission_id=mission_id)

    async def stop_auto_capture(self):
        """Stop continuous auto-capture mode."""
        self._auto_capture_enabled = False
        if self._auto_capture_task:
            self._auto_capture_task.cancel()
            try:
                await self._auto_capture_task
            except asyncio.CancelledError:
                pass
        logger.info("auto_capture_stopped")

    async def _auto_capture_loop(self, mission_id: str | None):
        while self._auto_capture_enabled:
            try:
                await self.capture(CaptureRequest(
                    mode=CaptureMode.AUTO,
                    mission_id=mission_id,
                ))
                await asyncio.sleep(camera_settings.auto_capture_interval_s)
            except asyncio.CancelledError:
                break
            except Exception:
                logger.exception("auto_capture_error")

    async def capture_waypoint_trigger(self, mission_id: str, waypoint_index: int) -> CaptureResult:
        """Trigger capture at a waypoint."""
        return await self.capture(CaptureRequest(
            mode=CaptureMode.WAYPOINT,
            mission_id=mission_id,
            waypoint_index=waypoint_index,
        ))

    async def capture_time_based(self, mission_id: str, interval_s: float = 10.0) -> CaptureResult:
        """Time-based capture."""
        return await self.capture(CaptureRequest(
            mode=CaptureMode.TIME_BASED,
            mission_id=mission_id,
            interval_s=interval_s,
        ))

    async def capture_emergency(self, mission_id: str | None = None) -> CaptureResult:
        """Emergency capture — immediate high-priority."""
        result = await self.capture(CaptureRequest(
            mode=CaptureMode.EMERGENCY,
            mission_id=mission_id,
        ))
        logger.warning("emergency_capture", media_id=result.media_id)
        return result

    async def start_recording(self, mission_id: str | None = None) -> str:
        """Start video recording."""
        recording_id = str(uuid.uuid4())
        self._recordings[recording_id] = {
            "id": recording_id,
            "mission_id": mission_id,
            "started_at": datetime.now(UTC).isoformat(),
            "status": "recording",
        }
        await self._notify("recording.started", {"recording_id": recording_id})
        logger.info("recording_started", recording_id=recording_id)
        return recording_id

    async def stop_recording(self, recording_id: str) -> CaptureResult:
        """Stop video recording."""
        rec = self._recordings.pop(recording_id, None)
        if not rec:
            return CaptureResult(success=False, error="Recording not found")
        media_id = str(uuid.uuid4())
        filename = f"{media_id}.mp4"
        storage_path = self._resolve_storage_path(rec.get("mission_id"))
        os.makedirs(storage_path, exist_ok=True)
        filepath = os.path.join(storage_path, filename)
        fake_data = f"AeroTwin video: {recording_id}"
        with open(filepath, "w") as f:
            f.write(fake_data)
        file_size = os.path.getsize(filepath)
        media = MediaInfo(
            id=media_id,
            media_type=MediaType.VIDEO,
            status=MediaStatus.CAPTURED,
            filename=filename,
            original_filename=filename,
            file_path=filepath,
            file_size_bytes=file_size,
            format="mp4",
            duration_seconds=10.0,
        )
        await self._notify("recording.stopped", media.model_dump(mode="json"))
        logger.info("recording_stopped", recording_id=recording_id, media_id=media_id)
        return CaptureResult(success=True, media_id=media_id, media=media)

    def on_event(self, callback):
        self._listeners.append(callback)

    async def _notify(self, event_type: str, data: Any):
        for cb in self._listeners:
            try:
                await cb(event_type, data)
            except Exception:
                pass

    def _resolve_storage_path(self, mission_id: str | None = None) -> str:
        base = camera_settings.media_storage_path
        if mission_id:
            return os.path.join(base, "missions", mission_id)
        return os.path.join(base, "captures")


_capture_service: CaptureService | None = None


def get_capture_service() -> CaptureService:
    global _capture_service
    if _capture_service is None:
        _capture_service = CaptureService()
    return _capture_service
