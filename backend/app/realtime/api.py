import asyncio
import logging

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse

from app.auth.websocket_auth import (
    WS_AUTH_CLOSE_CODE,
    WS_AUTH_FAILURE_MESSAGE,
    authenticate_websocket,
)
from app.realtime.models import WSMessage
from app.realtime.sse_manager import get_sse_manager
from app.realtime.websocket_manager import get_ws_manager

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Real-time"])


async def _reject_unauthorized(websocket: WebSocket) -> None:
    """Reject an unauthenticated WebSocket handshake (audited)."""
    try:
        from app.security.enums import SecurityEventType
        from app.security.models import SecurityEvent
        from app.security.monitoring import get_security_monitor

        monitor = get_security_monitor()
        await monitor.record_event(SecurityEvent(
            event_type=SecurityEventType.WS_UNAUTHORIZED,
            severity="warning",
            actor="unknown",
            actor_type="user",
            details={"path": websocket.url.path},
            ip_address=websocket.client.host if websocket.client else None,
        ))
    except Exception:
        logger.exception("Failed to audit WebSocket rejection")
    await websocket.close(code=WS_AUTH_CLOSE_CODE, reason=WS_AUTH_FAILURE_MESSAGE)


async def _audit_ws_connected(user_id: str, websocket: WebSocket) -> None:
    try:
        from app.security.enums import SecurityEventType
        from app.security.models import SecurityEvent
        from app.security.monitoring import get_security_monitor

        monitor = get_security_monitor()
        await monitor.record_event(SecurityEvent(
            event_type=SecurityEventType.WS_CONNECTED,
            severity="info",
            actor=user_id,
            actor_type="user",
            resource="realtime",
            details={"path": websocket.url.path},
            ip_address=websocket.client.host if websocket.client else None,
        ))
    except Exception:
        logger.exception("Failed to audit WebSocket connection")


@router.websocket("/realtime/ws")
async def realtime_websocket(
    websocket: WebSocket,
    rooms: str = Query("", description="Comma-separated list of rooms"),
    client_id: str = Query("", description="Optional client ID"),
):
    claims = authenticate_websocket(websocket)
    if claims is None:
        await _reject_unauthorized(websocket)
        return

    user_id = claims.get("sub", "")
    ws_manager = get_ws_manager()
    cid = client_id or f"ws_{id(websocket)}"
    room_list = [r.strip() for r in rooms.split(",") if r.strip()]
    await ws_manager.connect(websocket, cid, user_id=user_id, rooms=room_list)
    await _audit_ws_connected(user_id, websocket)

    try:
        while True:
            raw = await websocket.receive_json()
            msg_type = raw.get("type", "")
            data = raw.get("data", {})

            if msg_type == "ping":
                await websocket.send_json({"type": "pong", "data": {}})
            elif msg_type == "subscribe":
                new_rooms = data.get("rooms", [])
                for room in new_rooms:
                    await ws_manager.join_room(cid, room)
                await websocket.send_json({
                    "type": "subscribed",
                    "data": {"rooms": ws_manager.get_connection_info(cid).rooms if ws_manager.get_connection_info(cid) else []},
                })
            elif msg_type == "unsubscribe":
                leave_rooms = data.get("rooms", [])
                for room in leave_rooms:
                    await ws_manager.leave_room(cid, room)
            elif msg_type == "broadcast":
                room = data.get("room", "")
                payload = data.get("message", {})
                msg = WSMessage(type="broadcast", data=payload, room=room)
                if room:
                    await ws_manager.broadcast_to_room(room, msg)
                else:
                    await ws_manager.broadcast_all(msg)
            else:
                await websocket.send_json({
                    "type": "error",
                    "data": {"message": f"Unknown message type: {msg_type}"},
                })
    except WebSocketDisconnect:
        logger.info("WebSocket disconnected: %s", cid)
    except Exception:
        logger.exception("WebSocket error for client %s", cid)
    finally:
        await ws_manager.disconnect(cid)


@router.websocket("/realtime/ws/tower/{tower_id}")
async def tower_websocket(
    websocket: WebSocket,
    tower_id: str,
    client_id: str = Query("", description="Optional client ID"),
):
    claims = authenticate_websocket(websocket)
    if claims is None:
        await _reject_unauthorized(websocket)
        return

    user_id = claims.get("sub", "")
    ws_manager = get_ws_manager()
    cid = client_id or f"ws_tower_{id(websocket)}"
    await ws_manager.connect(websocket, cid, user_id=user_id, rooms=[f"tower:{tower_id}"])
    await _audit_ws_connected(user_id, websocket)

    try:
        while True:
            raw = await websocket.receive_json()
            msg_type = raw.get("type", "")
            data = raw.get("data", {})

            if msg_type == "ping":
                await websocket.send_json({"type": "pong", "data": {}})
            elif msg_type in ("subscribe", "unsubscribe"):
                pass
            else:
                await websocket.send_json({
                    "type": "error",
                    "data": {"message": f"Unknown message type: {msg_type}"},
                })
    except WebSocketDisconnect:
        logger.info("Tower WebSocket disconnected: %s (tower=%s)", cid, tower_id)
    except Exception:
        logger.exception("Tower WebSocket error for client %s", cid)
    finally:
        await ws_manager.disconnect(cid)


@router.get("/realtime/events")
async def sse_events(
    rooms: str = Query("", description="Comma-separated list of rooms"),
    client_id: str = Query("", description="Optional client ID"),
):
    sse_manager = get_sse_manager()
    cid = client_id or f"sse_{id(sse_manager)}"
    room_list = [r.strip() for r in rooms.split(",") if r.strip()]
    await sse_manager.subscribe(cid, rooms=room_list)

    async def event_generator():
        try:
            async for event in sse_manager.event_stream(cid):
                yield event
        except asyncio.CancelledError:
            pass
        finally:
            await sse_manager.unsubscribe(cid)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/realtime/connections")
async def get_connections():
    ws_manager = get_ws_manager()
    sse_manager = get_sse_manager()
    return {
        "websocket": ws_manager.get_stats(),
        "sse": sse_manager.get_stats(),
    }


@router.post("/realtime/broadcast")
async def broadcast_message(
    room: str = Query("", description="Target room (empty = all)"),
    type: str = "broadcast",
    data: dict = {},
):
    ws_manager = get_ws_manager()
    msg = WSMessage(type=type, data=data, room=room or None)
    if room:
        sent = await ws_manager.broadcast_to_room(room, msg)
    else:
        sent = await ws_manager.broadcast_all(msg)
    return {"sent": sent, "room": room or "all"}
