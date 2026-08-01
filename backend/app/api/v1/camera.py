"""Camera & Media Pipeline API — discovery, capture, media management, WebSocket.

Security hardening (Phase D12):
- Mutating endpoints require the ``camera:control`` permission and are
  written to the compliance audit trail.
- Read endpoints require an authenticated user.
- The camera WebSocket requires a valid access token (query param or
  ``access_token`` subprotocol).
"""

import structlog
from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect
from fastapi.responses import Response

from app.audit.recorder import record_audit_entry
from app.auth.dependencies import get_current_user, require_permission
from app.auth.websocket_auth import (
    WS_AUTH_CLOSE_CODE,
    WS_AUTH_FAILURE_MESSAGE,
    authenticate_websocket,
)
from app.camera.camera_service import get_camera_service
from app.camera.capture_service import get_capture_service
from app.camera.media_service import get_media_service
from app.camera.models import (
    CameraSettingsModel,
    CaptureMode,
    CaptureRequest,
    MediaFilterParams,
)
from app.realtime.websocket_manager import get_ws_manager
from app.security.enums import SecurityEventType
from app.security.models import SecurityEvent
from app.security.monitoring import get_security_monitor

logger = structlog.get_logger(__name__)
router = APIRouter(tags=["Camera & Media"])

_CONTROL_PERMISSION = "camera:control"


async def _audit_camera(
    action: str,
    current_user,
    resource_id: str | None = None,
    status: str = "success",
    details: str | None = None,
    input_data: dict | None = None,
) -> None:
    """Write a camera action to the compliance audit trail."""
    try:
        await record_audit_entry(
            action=action,
            resource_type="camera",
            resource_id=resource_id,
            actor=str(current_user.id),
            actor_type="user",
            details=details or action,
            input_data=input_data or {},
            status=status,
        )
    except Exception:
        logger.warning("audit_write_failed", action=action)


# ── Camera Discovery & Status ─────────────────────────────────────


@router.get("/cameras")
async def get_cameras(current_user=Depends(get_current_user)):
    svc = get_camera_service()
    cameras = svc.get_all_cameras()
    return {"cameras": [c.model_dump(mode="json") for c in cameras], "count": len(cameras)}


@router.get("/cameras/discover")
async def discover_cameras(current_user=Depends(get_current_user)):
    svc = get_camera_service()
    discovered = await svc.discover_cameras()
    return {"discovered": [c.model_dump(mode="json") for c in discovered], "count": len(discovered)}


@router.get("/cameras/{camera_id}")
async def get_camera(camera_id: str = "default", current_user=Depends(get_current_user)):
    svc = get_camera_service()
    cam = svc.get_camera(camera_id)
    if not cam:
        return {"error": "Camera not found"}, 404
    return cam.model_dump(mode="json")


@router.get("/cameras/{camera_id}/health")
async def get_camera_health(camera_id: str = "default", current_user=Depends(get_current_user)):
    svc = get_camera_service()
    health = svc.get_camera_health(camera_id)
    return health.model_dump(mode="json")


# ── Camera Settings ───────────────────────────────────────────────


@router.get("/cameras/{camera_id}/settings")
async def get_camera_settings(camera_id: str = "default", current_user=Depends(get_current_user)):
    svc = get_camera_service()
    settings = svc.get_camera_settings(camera_id)
    if not settings:
        return {"error": "Camera not found"}, 404
    return settings.model_dump(mode="json")


@router.put("/cameras/{camera_id}/settings")
async def update_camera_settings(
    camera_id: str,
    settings: CameraSettingsModel,
    current_user=Depends(require_permission(_CONTROL_PERMISSION)),
):
    svc = get_camera_service()
    success = svc.update_camera_settings(camera_id, settings)
    await _audit_camera(
        "camera.settings.update", current_user, resource_id=camera_id,
        status="success" if success else "failure",
        input_data={"settings": settings.model_dump()},
    )
    return {"success": success}


# ── Storage ───────────────────────────────────────────────────────


@router.get("/storage/usage")
async def get_storage_usage(current_user=Depends(get_current_user)):
    svc = get_camera_service()
    usage = svc.get_storage_usage()
    return usage.model_dump(mode="json")


# ── Capture ───────────────────────────────────────────────────────


@router.post("/capture")
async def capture_image(
    req: CaptureRequest | None = None,
    current_user=Depends(require_permission(_CONTROL_PERMISSION)),
):
    request = req or CaptureRequest()
    svc = get_capture_service()
    result = await svc.capture(request)
    if result.success and result.media:
        get_media_service().register_media(result.media)
    await _audit_camera(
        "camera.capture", current_user,
        status="success" if result.success else "failure",
        input_data={"mode": request.mode.value if hasattr(request.mode, "value") else None},
    )
    return result.model_dump(mode="json")


@router.post("/capture/burst")
async def capture_burst(
    req: CaptureRequest | None = None,
    current_user=Depends(require_permission(_CONTROL_PERMISSION)),
):
    request = req or CaptureRequest(mode=CaptureMode.BURST, burst_count=5)
    svc = get_capture_service()
    results = await svc.capture_burst(request)
    media_svc = get_media_service()
    for r in results:
        if r.success and r.media:
            media_svc.register_media(r.media)
    await _audit_camera(
        "camera.capture.burst", current_user,
        status="success" if any(r.success for r in results) else "failure",
        input_data={"count": len(results)},
    )
    return {"results": [r.model_dump(mode="json") for r in results], "count": len(results)}


@router.post("/capture/auto/start")
async def start_auto_capture(
    mission_id: str | None = Query(None),
    current_user=Depends(require_permission(_CONTROL_PERMISSION)),
):
    svc = get_capture_service()
    await svc.start_auto_capture(mission_id)
    await _audit_camera(
        "camera.capture.auto_start", current_user,
        input_data={"mission_id": mission_id},
    )
    return {"success": True, "mode": "auto"}


@router.post("/capture/auto/stop")
async def stop_auto_capture(current_user=Depends(require_permission(_CONTROL_PERMISSION))):
    svc = get_capture_service()
    await svc.stop_auto_capture()
    await _audit_camera("camera.capture.auto_stop", current_user)
    return {"success": True}


@router.post("/capture/emergency")
async def capture_emergency(
    mission_id: str | None = Query(None),
    current_user=Depends(require_permission(_CONTROL_PERMISSION)),
):
    svc = get_capture_service()
    result = await svc.capture_emergency(mission_id)
    if result.success and result.media:
        get_media_service().register_media(result.media)
    await _audit_camera(
        "camera.capture.emergency", current_user,
        status="success" if result.success else "failure",
        input_data={"mission_id": mission_id},
    )
    return result.model_dump(mode="json")


# ── Recording ─────────────────────────────────────────────────────


@router.post("/recording/start")
async def start_recording(
    mission_id: str | None = Query(None),
    current_user=Depends(require_permission(_CONTROL_PERMISSION)),
):
    svc = get_capture_service()
    recording_id = await svc.start_recording(mission_id)
    await _audit_camera(
        "camera.recording.start", current_user,
        input_data={"mission_id": mission_id},
        details=f"Recording {recording_id} started",
    )
    return {"success": True, "recording_id": recording_id}


@router.post("/recording/stop")
async def stop_recording(
    recording_id: str = Query(...),
    current_user=Depends(require_permission(_CONTROL_PERMISSION)),
):
    svc = get_capture_service()
    result = await svc.stop_recording(recording_id)
    if result.success and result.media:
        get_media_service().register_media(result.media)
    await _audit_camera(
        "camera.recording.stop", current_user, resource_id=recording_id,
        status="success" if result.success else "failure",
    )
    return result.model_dump(mode="json")


# ── Media Library ─────────────────────────────────────────────────


@router.post("/media/upload")
async def upload_media(
    media_id: str = Query(...),
    current_user=Depends(require_permission(_CONTROL_PERMISSION)),
):
    svc = get_media_service()
    success = await svc.upload_media(media_id)
    await _audit_camera(
        "camera.media.upload", current_user, resource_id=media_id,
        status="success" if success else "failure",
    )
    return {"success": success}


@router.get("/media/{media_id}")
async def get_media(media_id: str, current_user=Depends(get_current_user)):
    svc = get_media_service()
    media = svc.get_media(media_id)
    if not media:
        return {"error": "Media not found"}, 404
    return media.model_dump(mode="json")


@router.get("/media/{media_id}/download")
async def download_media(media_id: str, current_user=Depends(get_current_user)):
    svc = get_media_service()
    data, filename = await svc.download_media(media_id)
    if data is None:
        return {"error": "Media not found"}, 404
    media = svc.get_media(media_id)
    content_type = "video/mp4" if media and media.media_type.value == "video" else f"image/{media.format}" if media else "application/octet-stream"
    return Response(content=data, media_type=content_type, headers={"Content-Disposition": f'attachment; filename="{filename}"'})


@router.get("/media/{media_id}/thumbnail")
async def get_thumbnail(media_id: str, current_user=Depends(get_current_user)):
    svc = get_media_service()
    thumb_path = svc.generate_thumbnail(media_id)
    if not thumb_path or not os.path.exists(thumb_path):
        return {"error": "Thumbnail not found"}, 404
    with open(thumb_path, "rb") as f:
        data = f.read()
    return Response(content=data, media_type="image/jpeg")


@router.get("/media/{media_id}/metadata")
async def get_media_metadata(media_id: str, current_user=Depends(get_current_user)):
    svc = get_media_service()
    media = svc.get_media(media_id)
    if not media:
        return {"error": "Media not found"}, 404
    return media.model_dump(mode="json")


@router.put("/media/{media_id}/metadata")
async def update_media_metadata(
    media_id: str,
    metadata: dict,
    current_user=Depends(require_permission(_CONTROL_PERMISSION)),
):
    svc = get_media_service()
    media = svc.update_metadata(media_id, metadata)
    if not media:
        return {"error": "Media not found"}, 404
    await _audit_camera(
        "camera.media.metadata_update", current_user, resource_id=media_id,
        input_data={"metadata": metadata},
    )
    return media.model_dump(mode="json")


@router.delete("/media/{media_id}")
async def delete_media(
    media_id: str,
    permanent: bool = Query(False),
    current_user=Depends(require_permission(_CONTROL_PERMISSION)),
):
    svc = get_media_service()
    success = svc.delete_media(media_id, permanent=permanent)
    await _audit_camera(
        "camera.media.delete", current_user, resource_id=media_id,
        status="success" if success else "failure",
        input_data={"permanent": permanent},
    )
    return {"success": success}


@router.post("/media/list")
async def list_media(
    filters: MediaFilterParams | None = None,
    current_user=Depends(get_current_user),
):
    svc = get_media_service()
    result = svc.list_media(filters or MediaFilterParams())
    return result.model_dump(mode="json")


@router.get("/media/{media_id}/checksum")
async def verify_checksum(media_id: str, current_user=Depends(get_current_user)):
    svc = get_media_service()
    valid = svc.verify_checksum(media_id)
    return {"media_id": media_id, "checksum_valid": valid}


# ── Mission Media ─────────────────────────────────────────────────


@router.get("/missions/media")
async def get_mission_folders(current_user=Depends(get_current_user)):
    svc = get_media_service()
    folders = svc.get_mission_folders()
    return {"folders": [f.model_dump(mode="json") for f in folders], "count": len(folders)}


@router.get("/missions/{mission_id}/media")
async def get_mission_media(mission_id: str, current_user=Depends(get_current_user)):
    svc = get_media_service()
    media_list = svc.get_media_by_mission(mission_id)
    return {"media": [m.model_dump(mode="json") for m in media_list], "count": len(media_list)}


# ── Camera Events ─────────────────────────────────────────────────


@router.get("/cameras/{camera_id}/events")
async def get_camera_events(
    camera_id: str = "default",
    limit: int = Query(100, ge=1, le=1000),
    current_user=Depends(get_current_user),
):
    svc = get_camera_service()
    events = svc.get_events(limit=limit)
    return {"events": [e.model_dump(mode="json") for e in events if e.camera_id == camera_id], "count": len(events)}


# ── WebSocket ─────────────────────────────────────────────────────


@router.websocket("/ws/camera")
async def camera_websocket(websocket: WebSocket):
    client_id = f"camera_ws_{id(websocket)}"
    claims = authenticate_websocket(websocket)
    if claims is None:
        monitor = get_security_monitor()
        await monitor.record_event(SecurityEvent(
            event_type=SecurityEventType.WS_UNAUTHORIZED,
            severity="warning",
            actor="unknown",
            actor_type="user",
            resource="camera",
            resource_id="ws",
            details={"path": websocket.url.path},
            ip_address=websocket.client.host if websocket.client else None,
        ))
        await websocket.close(code=WS_AUTH_CLOSE_CODE, reason=WS_AUTH_FAILURE_MESSAGE)
        return
    monitor = get_security_monitor()
    await monitor.record_event(SecurityEvent(
        event_type=SecurityEventType.WS_CONNECTED,
        severity="info",
        actor=claims.get("sub", ""),
        actor_type="user",
        resource="camera",
        resource_id="ws",
        details={"path": websocket.url.path},
        ip_address=websocket.client.host if websocket.client else None,
    ))
    ws_manager = get_ws_manager()
    await ws_manager.connect(websocket, client_id, rooms=["camera"])
    try:
        while True:
            raw = await websocket.receive_json()
            msg_type = raw.get("type", "")
            if msg_type == "ping":
                await websocket.send_json({"type": "pong", "data": {}})
    except WebSocketDisconnect:
        logger.info("camera_ws_disconnected", client_id=client_id)
    except Exception:
        logger.exception("camera_ws_error", client_id=client_id)
    finally:
        await ws_manager.disconnect(client_id)


import os  # noqa: E402 — needed for thumbnail endpoint
