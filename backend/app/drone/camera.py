"""Camera integration service — delegates to the enterprise Camera & Media Pipeline."""

from app.drone.models import CameraCaptureRequest, CameraCaptureResult


class CameraService:
    """Legacy adapter — delegates to the enterprise CameraService."""

    async def capture(self, request: CameraCaptureRequest | None = None) -> CameraCaptureResult:
        from app.camera.capture_service import get_capture_service
        from app.camera.models import CaptureMode, CaptureRequest
        svc = get_capture_service()
        req = CaptureRequest(
            mode=CaptureMode.MANUAL,
            mission_id=request.mission_id if request else None,
            waypoint_index=request.waypoint_index if request else None,
        )
        result = await svc.capture(req)
        if result.success and result.media:
            from app.camera.media_service import get_media_service
            get_media_service().register_media(result.media)
            return CameraCaptureResult(
                image_id=result.media_id or "",
                file_path=result.media.file_path,
                latitude=result.media.metadata.latitude,
                longitude=result.media.metadata.longitude,
                altitude=result.media.metadata.altitude,
                heading=result.media.metadata.heading,
                file_size_bytes=result.media.file_size_bytes,
            )
        return CameraCaptureResult()

    async def capture_at_waypoints(self, waypoint_indices: list[int]) -> list[CameraCaptureResult]:
        results = []
        for idx in waypoint_indices:
            req = CameraCaptureRequest(waypoint_index=idx, triggered_by="waypoint")
            result = await self.capture(req)
            results.append(result)
        return results

    async def capture_continuous(self, interval_seconds: float = 5.0) -> list[CameraCaptureResult]:
        results = []
        for _ in range(5):
            result = await self.capture()
            results.append(result)
            import asyncio
            await asyncio.sleep(interval_seconds)
        return results


_camera_service: CameraService | None = None


def get_camera_service() -> CameraService:
    global _camera_service
    if _camera_service is None:
        _camera_service = CameraService()
    return _camera_service
