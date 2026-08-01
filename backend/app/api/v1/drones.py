"""Drone management API routes — enterprise connection, telemetry, and health.

Security hardening (Phase D12):
- Flight-control and mission endpoints require the ``drone:control`` permission.
- Read-only endpoints require an authenticated user.
- Every control action is written to the compliance audit trail.
"""

import structlog
from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect

from app.audit.recorder import record_audit_entry
from app.auth.dependencies import get_current_user, require_permission
from app.drone.camera import get_camera_service
from app.drone.manager import get_drone_manager
from app.drone.mission import get_mission_service
from app.drone.models import (
    CameraCaptureRequest,
    ConnectionState,
    DroneActionRequest,
    DroneConnectionRequest,
    MissionPlan,
)
from app.drone.safety import get_safety_service
from app.drone.simulation import get_sitl_simulator
from app.realtime.websocket_manager import get_ws_manager

logger = structlog.get_logger(__name__)
router = APIRouter(tags=["Drones"])

_CONTROL_PERMISSION = "drone:control"


async def _audit_drone(
    action: str,
    current_user,
    resource_id: str = "default",
    status: str = "success",
    details: str | None = None,
    input_data: dict | None = None,
    output_data: dict | None = None,
) -> None:
    """Write a drone control action to the compliance audit trail."""
    try:
        await record_audit_entry(
            action=action,
            resource_type="drone",
            resource_id=resource_id,
            actor=str(current_user.id),
            actor_type="user",
            details=details or action,
            input_data=input_data or {},
            output_data=output_data or {},
            status=status,
        )
    except Exception:
        logger.warning("audit_write_failed", action=action)


# ── Connection Management ─────────────────────────────────────────


@router.post("/connect")
async def connect_drone(
    req: DroneConnectionRequest,
    current_user=Depends(require_permission(_CONTROL_PERMISSION)),
):
    manager = get_drone_manager()
    success = await manager.connect("default", req.connection_string)
    info = manager.get_drone_info()
    await _audit_drone(
        "drone.connect",
        current_user,
        status="success" if success else "failure",
        details=f"Connect to {req.connection_string}",
        input_data={"connection_string": req.connection_string},
        output_data={"success": success},
    )
    return {"success": success, "drone": info.model_dump(mode="json")}


@router.post("/disconnect")
async def disconnect_drone(
    current_user=Depends(require_permission(_CONTROL_PERMISSION)),
):
    manager = get_drone_manager()
    await manager.disconnect()
    await _audit_drone("drone.disconnect", current_user)
    return {"success": True}


@router.post("/reconnect")
async def reconnect_drone(
    current_user=Depends(require_permission(_CONTROL_PERMISSION)),
):
    manager = get_drone_manager()
    success = await manager.reconnect()
    await _audit_drone(
        "drone.reconnect", current_user,
        status="success" if success else "failure",
        output_data={"success": success},
    )
    return {"success": success}


@router.post("/ping")
async def ping_drone(
    current_user=Depends(require_permission(_CONTROL_PERMISSION)),
):
    """Ping the drone connection. Returns round-trip health."""
    manager = get_drone_manager()
    state = manager.get_connection_state()
    info = manager.get_drone_info()
    health = manager.get_health("default")
    return {
        "connected": state == ConnectionState.CONNECTED,
        "state": state.value,
        "latency_ms": health.latency_ms,
        "uptime_seconds": info.uptime_seconds,
    }


# ── Discovery ─────────────────────────────────────────────────────


@router.get("/discover")
async def discover_drones(
    timeout: float = Query(3.0, ge=0.5, le=30.0),
    current_user=Depends(get_current_user),
):
    manager = get_drone_manager()
    discovered = await manager.discover(timeout=timeout)
    return {"discovered": discovered, "count": len(discovered)}


# ── Status & Telemetry ────────────────────────────────────────────


@router.get("/info")
async def get_drone_info(current_user=Depends(get_current_user)):
    manager = get_drone_manager()
    info = manager.get_drone_info()
    return info.model_dump(mode="json")


@router.get("/status")
async def get_drone_status(current_user=Depends(get_current_user)):
    """Comprehensive drone status including connection state and health."""
    manager = get_drone_manager()
    info = manager.get_drone_info()
    health = manager.get_health("default")
    state = manager.get_connection_state()
    return {
        "info": info.model_dump(mode="json"),
        "health": health.model_dump(mode="json"),
        "connection_state": state.value,
    }


@router.get("/telemetry")
async def get_telemetry(current_user=Depends(get_current_user)):
    manager = get_drone_manager()
    telem = manager.get_telemetry()
    return telem.model_dump(mode="json")


@router.get("/health")
async def get_drone_health(current_user=Depends(get_current_user)):
    """Detailed health metrics for the drone connection."""
    manager = get_drone_manager()
    health = manager.get_health("default")
    state = manager.get_connection_state()
    info = manager.get_drone_info()
    return {
        "connected": state == ConnectionState.CONNECTED,
        "connection_state": state.value,
        "health": health.model_dump(mode="json"),
        "uptime_seconds": info.uptime_seconds,
        "connection_quality": info.connection_quality,
    }


@router.get("/connected")
async def is_connected(current_user=Depends(get_current_user)):
    manager = get_drone_manager()
    return {"connected": manager.is_connected}


# ── History ───────────────────────────────────────────────────────


@router.get("/history")
async def get_connection_history(
    limit: int = Query(100, ge=1, le=1000),
    current_user=Depends(get_current_user),
):
    manager = get_drone_manager()
    history = manager.get_connection_history(limit=limit)
    return {
        "events": [e.model_dump(mode="json") for e in history],
        "count": len(history),
    }


@router.get("/export-logs")
async def export_connection_logs(current_user=Depends(get_current_user)):
    manager = get_drone_manager()
    events = manager.get_connection_history(limit=1000)
    lines = []
    for e in events:
        lines.append(f"[{e.timestamp}] {e.event_type} | drone={e.drone_id} | {e.details}")
    return {"logs": "\n".join(lines), "count": len(lines)}


# ── Flight Control (user-initiated only) ──────────────────────────


@router.post("/arm")
async def arm(current_user=Depends(require_permission(_CONTROL_PERMISSION))):
    manager = get_drone_manager()
    drone = manager.get_drone()
    if not drone:
        await _audit_drone(
            "drone.arm", current_user, status="failure", details="No drone connected"
        )
        return {"success": False, "error": "No drone connected"}
    success = await drone.arm()
    await _audit_drone(
        "drone.arm", current_user,
        status="success" if success else "failure",
        output_data={"success": success},
    )
    return {"success": success}


@router.post("/disarm")
async def disarm(current_user=Depends(require_permission(_CONTROL_PERMISSION))):
    manager = get_drone_manager()
    drone = manager.get_drone()
    if not drone:
        await _audit_drone(
            "drone.disarm", current_user, status="failure", details="No drone connected"
        )
        return {"success": False, "error": "No drone connected"}
    success = await drone.disarm()
    await _audit_drone(
        "drone.disarm", current_user,
        status="success" if success else "failure",
        output_data={"success": success},
    )
    return {"success": success}


@router.post("/takeoff")
async def takeoff(current_user=Depends(require_permission(_CONTROL_PERMISSION))):
    manager = get_drone_manager()
    drone = manager.get_drone()
    if not drone:
        await _audit_drone(
            "drone.takeoff", current_user, status="failure", details="No drone connected"
        )
        return {"success": False, "error": "No drone connected"}
    success = await drone.takeoff()
    await _audit_drone(
        "drone.takeoff", current_user,
        status="success" if success else "failure",
        output_data={"success": success},
    )
    return {"success": success}


@router.post("/land")
async def land(current_user=Depends(require_permission(_CONTROL_PERMISSION))):
    manager = get_drone_manager()
    drone = manager.get_drone()
    if not drone:
        await _audit_drone(
            "drone.land", current_user, status="failure", details="No drone connected"
        )
        return {"success": False, "error": "No drone connected"}
    success = await drone.land()
    await _audit_drone(
        "drone.land", current_user,
        status="success" if success else "failure",
        output_data={"success": success},
    )
    return {"success": success}


@router.post("/rtl")
async def return_to_launch(current_user=Depends(require_permission(_CONTROL_PERMISSION))):
    manager = get_drone_manager()
    drone = manager.get_drone()
    if not drone:
        await _audit_drone(
            "drone.rtl", current_user, status="failure", details="No drone connected"
        )
        return {"success": False, "error": "No drone connected"}
    success = await drone.return_to_launch()
    await _audit_drone(
        "drone.rtl", current_user,
        status="success" if success else "failure",
        output_data={"success": success},
    )
    return {"success": success}


@router.post("/hold")
async def hold(current_user=Depends(require_permission(_CONTROL_PERMISSION))):
    manager = get_drone_manager()
    drone = manager.get_drone()
    if not drone:
        await _audit_drone(
            "drone.hold", current_user, status="failure", details="No drone connected"
        )
        return {"success": False, "error": "No drone connected"}
    success = await drone.hold()
    await _audit_drone(
        "drone.hold", current_user,
        status="success" if success else "failure",
        output_data={"success": success},
    )
    return {"success": success}


@router.post("/emergency-stop")
async def emergency_stop(current_user=Depends(require_permission(_CONTROL_PERMISSION))):
    manager = get_drone_manager()
    drone = manager.get_drone()
    if not drone:
        await _audit_drone(
            "drone.emergency_stop", current_user, status="failure",
            details="No drone connected",
        )
        return {"success": False, "error": "No drone connected"}
    success = await drone.emergency_stop()
    await _audit_drone(
        "drone.emergency_stop", current_user,
        status="success" if success else "failure",
        output_data={"success": success},
    )
    return {"success": success}


@router.post("/action")
async def drone_action(
    req: DroneActionRequest,
    current_user=Depends(require_permission(_CONTROL_PERMISSION)),
):
    manager = get_drone_manager()
    drone = manager.get_drone()
    if not drone:
        await _audit_drone(
            "drone.action", current_user, status="failure", details="No drone connected",
            input_data={"action": req.action},
        )
        return {"success": False, "error": "No drone connected"}
    action_map = {
        "arm": drone.arm,
        "disarm": drone.disarm,
        "takeoff": drone.takeoff,
        "land": drone.land,
        "rtl": drone.return_to_launch,
        "hold": drone.hold,
        "emergency_stop": drone.emergency_stop,
    }
    handler = action_map.get(req.action)
    if not handler:
        await _audit_drone(
            "drone.action", current_user, status="failure",
            details=f"Unknown action: {req.action}",
            input_data={"action": req.action},
        )
        return {"success": False, "error": f"Unknown action: {req.action}"}
    success = await handler()
    await _audit_drone(
        "drone.action", current_user,
        status="success" if success else "failure",
        input_data={"action": req.action},
        output_data={"success": success},
    )
    return {"success": success}


# ── Mission ───────────────────────────────────────────────────────


@router.post("/mission/upload")
async def upload_mission(
    plan: MissionPlan,
    current_user=Depends(require_permission(_CONTROL_PERMISSION)),
):
    mission_service = get_mission_service()
    success = await mission_service.prepare_and_upload(plan)
    await _audit_drone(
        "drone.mission.upload", current_user,
        status="success" if success else "failure",
        resource_id=plan.id,
        input_data={"plan_id": plan.id, "waypoints": len(plan.waypoints or [])},
    )
    return {"success": success, "mission_id": plan.id}


@router.post("/mission/execute")
async def execute_mission(
    plan: MissionPlan,
    current_user=Depends(require_permission(_CONTROL_PERMISSION)),
):
    mission_service = get_mission_service()
    success = await mission_service.execute(plan)
    await _audit_drone(
        "drone.mission.execute", current_user,
        status="success" if success else "failure",
        input_data={"plan_id": plan.id, "waypoints": len(plan.waypoints or [])},
    )
    return {"success": success, "mission_id": plan.id}


@router.post("/mission/start")
async def start_mission(current_user=Depends(require_permission(_CONTROL_PERMISSION))):
    manager = get_drone_manager()
    drone = manager.get_drone()
    if not drone:
        await _audit_drone(
            "drone.mission.start", current_user, status="failure",
            details="No drone connected",
        )
        return {"success": False, "error": "No drone connected"}
    success = await drone.start_mission()
    await _audit_drone(
        "drone.mission.start", current_user,
        status="success" if success else "failure",
        output_data={"success": success},
    )
    return {"success": success}


@router.post("/mission/pause")
async def pause_mission(current_user=Depends(require_permission(_CONTROL_PERMISSION))):
    mission_service = get_mission_service()
    success = await mission_service.pause()
    await _audit_drone(
        "drone.mission.pause", current_user,
        status="success" if success else "failure",
    )
    return {"success": success}


@router.post("/mission/resume")
async def resume_mission(current_user=Depends(require_permission(_CONTROL_PERMISSION))):
    mission_service = get_mission_service()
    success = await mission_service.resume()
    await _audit_drone(
        "drone.mission.resume", current_user,
        status="success" if success else "failure",
    )
    return {"success": success}


@router.post("/mission/cancel")
async def cancel_mission(current_user=Depends(require_permission(_CONTROL_PERMISSION))):
    mission_service = get_mission_service()
    success = await mission_service.cancel()
    await _audit_drone(
        "drone.mission.cancel", current_user,
        status="success" if success else "failure",
    )
    return {"success": success}


@router.get("/mission/status")
async def mission_status(current_user=Depends(get_current_user)):
    mission_service = get_mission_service()
    status = mission_service.get_status()
    return status.model_dump(mode="json")


@router.post("/pre-flight-check")
async def pre_flight_check(
    plan: MissionPlan | None = None,
    current_user=Depends(require_permission(_CONTROL_PERMISSION)),
):
    safety = get_safety_service()
    result = await safety.run_pre_flight_checks(plan)
    await _audit_drone(
        "drone.pre_flight_check", current_user,
        status="success" if result.passed else "failure",
        input_data={"plan_id": getattr(plan, "id", None) if plan else None},
        output_data={"passed": result.passed, "errors": len(result.errors or [])},
    )
    return result.model_dump(mode="json")


@router.post("/capture")
async def capture_image(
    req: CameraCaptureRequest | None = None,
    current_user=Depends(require_permission(_CONTROL_PERMISSION)),
):
    camera = get_camera_service()
    result = await camera.capture(req)
    await _audit_drone(
        "drone.capture", current_user,
        status="success" if getattr(result, "success", True) else "failure",
        input_data={"mission_id": getattr(req, "mission_id", None) if req else None},
    )
    return result.model_dump(mode="json")


# ── Simulation ────────────────────────────────────────────────────


@router.post("/simulation/start-px4")
async def start_px4_sitl(
    sitl_path: str | None = None,
    current_user=Depends(require_permission(_CONTROL_PERMISSION)),
):
    sim = get_sitl_simulator()
    success = await sim.start_px4(sitl_path)
    await _audit_drone(
        "drone.simulation.start_px4", current_user,
        status="success" if success else "failure",
        input_data={"sitl_path": sitl_path},
    )
    return {"success": success, "connection": sim.get_connection_string()}


@router.post("/simulation/start-ardupilot")
async def start_ardupilot_sitl(
    sitl_path: str | None = None,
    current_user=Depends(require_permission(_CONTROL_PERMISSION)),
):
    sim = get_sitl_simulator()
    success = await sim.start_ardupilot(sitl_path)
    await _audit_drone(
        "drone.simulation.start_ardupilot", current_user,
        status="success" if success else "failure",
        input_data={"sitl_path": sitl_path},
    )
    return {"success": success, "connection": sim.get_connection_string()}


@router.post("/simulation/stop")
async def stop_simulation(current_user=Depends(require_permission(_CONTROL_PERMISSION))):
    sim = get_sitl_simulator()
    await sim.stop()
    await _audit_drone("drone.simulation.stop", current_user)
    return {"success": True}


@router.get("/simulation/status")
async def simulation_status(current_user=Depends(get_current_user)):
    sim = get_sitl_simulator()
    return {"running": sim.is_running(), "connection": sim.get_connection_string()}


# ── WebSocket (Telemetry + Status) ────────────────────────────────


@router.websocket("/ws/telemetry")
async def drone_telemetry_websocket(websocket: WebSocket, drone_id: str = Query("default")):
    from app.auth.websocket_auth import (
        WS_AUTH_CLOSE_CODE,
        WS_AUTH_FAILURE_MESSAGE,
        authenticate_websocket,
    )
    from app.security.enums import SecurityEventType
    from app.security.models import SecurityEvent
    from app.security.monitoring import get_security_monitor

    claims = authenticate_websocket(websocket)
    if claims is None:
        monitor = get_security_monitor()
        await monitor.record_event(SecurityEvent(
            event_type=SecurityEventType.WS_UNAUTHORIZED,
            severity="warning",
            actor="unknown",
            actor_type="user",
            resource="drone",
            resource_id=drone_id,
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
        resource="drone",
        resource_id=drone_id,
        details={"path": websocket.url.path},
        ip_address=websocket.client.host if websocket.client else None,
    ))
    ws_manager = get_ws_manager()
    client_id = f"drone_ws_{id(websocket)}"
    await ws_manager.connect(websocket, client_id, rooms=[f"drone:{drone_id}", "drones"])
    try:
        while True:
            raw = await websocket.receive_json()
            msg_type = raw.get("type", "")
            if msg_type == "ping":
                await websocket.send_json({"type": "pong", "data": {}})
    except WebSocketDisconnect:
        logger.info("drone_ws_disconnected", client_id=client_id)
    except Exception:
        logger.exception("drone_ws_error", client_id=client_id)
    finally:
        await ws_manager.disconnect(client_id)
