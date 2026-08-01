"""
AeroTwin AI — WebSocket Connection Manager

Manages WebSocket connections with room-based pub/sub, automatic
cleanup of disconnected clients, and integration with the event bus
for real-time broadcasting.

Design:
- Room-based subscription model (rooms = tower_id, dashboard, inspections, etc.)
- Automatic heartbeat monitoring
- Graceful cleanup on disconnect
- Integration with EventBus for automatic broadcasting
- Client ID generation for tracking
- Thread-safe connection management
"""

import asyncio
import json
import logging
from datetime import UTC, datetime

from fastapi import WebSocket

from app.realtime.models import WSConnectionInfo, WSMessage

logger = logging.getLogger(__name__)


class WebSocketManager:
    """Manages WebSocket connections with room-based pub/sub.

    Performance design (Phase D15):
    - Broadcasts encode the payload exactly once and reuse it for every
      client (previously one JSON encode per client).
    - Per-client writes are serialized with a lock (ASGI forbids
      concurrent sends on one connection) while fan-out across clients
      runs concurrently via asyncio.gather.
    - Coalescing mode: high-frequency streams (drone telemetry) are
      buffered per client and drained at consumer speed, keeping only the
      latest payload — a slow client never back-pressures the hot path and
      never receives stale queues of packets.
    """

    _MAX_QUEUED = 64

    def __init__(self):
        self._connections: dict[str, WebSocket] = {}
        self._connection_info: dict[str, WSConnectionInfo] = {}
        self._rooms: dict[str, set[str]] = {}
        self._lock = asyncio.Lock()
        self._send_locks: dict[str, asyncio.Lock] = {}
        self._queues: dict[str, asyncio.Queue[str]] = {}
        self._drainers: dict[str, asyncio.Task] = {}
        self._heartbeat_task: asyncio.Task | None = None
        self._heartbeat_interval: int = 30
        self._event_bus = None

    async def connect(
        self,
        websocket: WebSocket,
        client_id: str,
        user_id: str | None = None,
        rooms: list[str] | None = None,
    ) -> None:
        await websocket.accept()
        async with self._lock:
            self._connections[client_id] = websocket
            self._connection_info[client_id] = WSConnectionInfo(
                client_id=client_id,
                connected_at=datetime.now(UTC),
                rooms=rooms or [],
                user_id=user_id,
            )
            if rooms:
                for room in rooms:
                    self._rooms.setdefault(room, set()).add(client_id)

    async def disconnect(self, client_id: str) -> None:
        async with self._lock:
            info = self._connection_info.pop(client_id, None)
            self._connections.pop(client_id, None)
            queue = self._queues.pop(client_id, None)
            drainer = self._drainers.pop(client_id, None)
            self._send_locks.pop(client_id, None)
            if info:
                for room in info.rooms:
                    room_clients = self._rooms.get(room)
                    if room_clients:
                        room_clients.discard(client_id)
                        if not room_clients:
                            self._rooms.pop(room, None)
        if drainer is not None and not drainer.done():
            drainer.cancel()
        if queue is not None:
            try:
                queue.put_nowait(None)  # type: ignore[arg-type]
            except asyncio.QueueFull:
                pass

    async def join_room(self, client_id: str, room: str) -> None:
        async with self._lock:
            info = self._connection_info.get(client_id)
            if info and client_id in self._connections:
                if room not in info.rooms:
                    info.rooms.append(room)
                self._rooms.setdefault(room, set()).add(client_id)

    async def leave_room(self, client_id: str, room: str) -> None:
        async with self._lock:
            info = self._connection_info.get(client_id)
            if info and room in info.rooms:
                info.rooms.remove(room)
            room_clients = self._rooms.get(room)
            if room_clients:
                room_clients.discard(client_id)
                if not room_clients:
                    self._rooms.pop(room, None)

    def _lock_for(self, client_id: str) -> asyncio.Lock:
        lock = self._send_locks.get(client_id)
        if lock is None:
            lock = asyncio.Lock()
            self._send_locks[client_id] = lock
        return lock

    def _encode(self, message: WSMessage) -> str:
        return json.dumps(message.model_dump(mode="json"), separators=(",", ":"))

    async def send_to_client(self, client_id: str, message: WSMessage) -> bool:
        ws = self._connections.get(client_id)
        if not ws:
            return False
        return await self._direct_send(client_id, ws, self._encode(message))

    async def _direct_send(self, client_id: str, ws: WebSocket, payload: str) -> bool:
        try:
            async with self._lock_for(client_id):
                await ws.send_text(payload)
            return True
        except Exception:
            logger.warning("Failed to send to client %s, removing", client_id)
            await self.disconnect(client_id)
            return False

    async def _enqueue(self, client_id: str, ws: WebSocket, payload: str) -> bool:
        """Buffer a payload for a client; drainer keeps only the latest."""
        queue = self._queues.get(client_id)
        if queue is None:
            async with self._lock:
                queue = self._queues.get(client_id)
                if queue is None:
                    queue = asyncio.Queue(maxsize=self._MAX_QUEUED)
                    self._queues[client_id] = queue
                    self._drainers[client_id] = asyncio.create_task(
                        self._drain_client(client_id, queue)
                    )
        try:
            queue.put_nowait(payload)
            return True
        except asyncio.QueueFull:
            return False

    async def _drain_client(self, client_id: str, queue: asyncio.Queue) -> None:
        while True:
            payload: str | None = await queue.get()
            latest: str | None = payload
            while True:
                try:
                    latest = queue.get_nowait()
                except asyncio.QueueEmpty:
                    break
            ws = self._connections.get(client_id)
            if ws is None:
                return
            if latest is None:
                return
            if not await self._direct_send(client_id, ws, latest):
                return

    async def broadcast_to_room(
        self, room: str, message: WSMessage, coalesce: bool = False
    ) -> int:
        async with self._lock:
            client_ids = list(self._rooms.get(room, set()))
        if not client_ids:
            return 0
        payload = self._encode(message)
        if coalesce:
            results = await asyncio.gather(
                *(
                    self._enqueue(cid, self._connections.get(cid), payload)
                    for cid in client_ids
                ),
                return_exceptions=True,
            )
            return sum(1 for r in results if r is True)
        results = await asyncio.gather(
            *(
                self._direct_send(cid, self._connections.get(cid), payload)
                for cid in client_ids
            ),
            return_exceptions=True,
        )
        return sum(1 for r in results if r is True)

    async def broadcast_to_rooms(
        self, rooms: list[str], message: WSMessage, coalesce: bool = False
    ) -> int:
        sent = 0
        for room in rooms:
            sent += await self.broadcast_to_room(room, message, coalesce=coalesce)
        return sent

    async def broadcast_all(self, message: WSMessage, coalesce: bool = False) -> int:
        async with self._lock:
            client_ids = list(self._connections.keys())
        if not client_ids:
            return 0
        payload = self._encode(message)
        if coalesce:
            results = await asyncio.gather(
                *(
                    self._enqueue(cid, self._connections.get(cid), payload)
                    for cid in client_ids
                ),
                return_exceptions=True,
            )
            return sum(1 for r in results if r is True)
        results = await asyncio.gather(
            *(
                self._direct_send(cid, self._connections.get(cid), payload)
                for cid in client_ids
            ),
            return_exceptions=True,
        )
        return sum(1 for r in results if r is True)

    def get_room_clients(self, room: str) -> list[str]:
        return list(self._rooms.get(room, set()))

    def get_connection_info(self, client_id: str) -> WSConnectionInfo | None:
        return self._connection_info.get(client_id)

    def get_stats(self) -> dict:
        return {
            "total_connections": len(self._connections),
            "total_rooms": len(self._rooms),
            "rooms": {room: len(clients) for room, clients in self._rooms.items()},
        }

    def get_active_rooms(self) -> list[str]:
        return list(self._rooms.keys())

    async def start_heartbeat(self, interval: int = 30) -> None:
        self._heartbeat_interval = interval
        if self._heartbeat_task and not self._heartbeat_task.done():
            return
        self._heartbeat_task = asyncio.create_task(self._heartbeat_loop())

    async def stop_heartbeat(self) -> None:
        if self._heartbeat_task and not self._heartbeat_task.done():
            self._heartbeat_task.cancel()
            try:
                await self._heartbeat_task
            except asyncio.CancelledError:
                pass
            self._heartbeat_task = None

    async def _heartbeat_loop(self) -> None:
        while True:
            await asyncio.sleep(self._heartbeat_interval)
            async with self._lock:
                client_ids = list(self._connections.keys())
            for cid in client_ids:
                ws = self._connections.get(cid)
                if not ws:
                    continue
                try:
                    await ws.send_json({"type": "ping", "data": {}})
                except Exception:
                    await self.disconnect(cid)

    async def listen_to_event_bus(self) -> None:
        try:
            from app.events.bus import get_event_bus
            self._event_bus = get_event_bus()
            from app.events.models import EventCategory
            async for event in self._event_bus.stream(
                categories=[
                    EventCategory.INSPECTION,
                    EventCategory.PREDICTION,
                    EventCategory.MAINTENANCE,
                    EventCategory.WORKFLOW,
                    EventCategory.AGENT,
                ]
            ):
                room = event.data.get("tower_id") or event.data.get("room") or "broadcast"
                msg = WSMessage(
                    type=f"{event.category.value}.{event.type}",
                    data=event.data,
                    correlation_id=event.correlation_id,
                    room=room,
                )
                await self.broadcast_to_room(room, msg)
        except ImportError:
            logger.warning("Event bus not available, realtime event integration disabled")


_manager: WebSocketManager | None = None


def get_ws_manager() -> WebSocketManager:
    global _manager
    if _manager is None:
        _manager = WebSocketManager()
    return _manager
