"""
AeroTwin AI — Server-Sent Events Manager

Manages SSE (Server-Sent Events) connections for live dashboard updates,
notification streams, and real-time data synchronization. More efficient
than WebSockets for unidirectional data flows.

Design:
- Async generator-based SSE streams
- Room-based subscriptions like WebSocket manager
- Event bus integration
- Auto-cleanup of disconnected clients
- Reconnection support with Last-Event-ID
"""

import asyncio
import json
import logging
from collections.abc import AsyncGenerator
from datetime import UTC, datetime
from typing import Any

from app.realtime.models import SSEMessage

logger = logging.getLogger(__name__)


class SSEManager:
    """Manages SSE connections with room-based subscriptions."""

    def __init__(self):
        self._clients: dict[str, dict[str, Any]] = {}
        self._queues: dict[str, asyncio.Queue[SSEMessage | None]] = {}
        self._rooms: dict[str, set[str]] = {}
        self._lock = asyncio.Lock()
        self._event_bus = None

    async def subscribe(self, client_id: str, rooms: list[str] | None = None) -> None:
        async with self._lock:
            self._queues[client_id] = asyncio.Queue()
            self._clients[client_id] = {
                "client_id": client_id,
                "rooms": rooms or [],
                "subscribed_at": datetime.now(UTC),
                "last_event_id": None,
            }
            if rooms:
                for room in rooms:
                    self._rooms.setdefault(room, set()).add(client_id)

    async def unsubscribe(self, client_id: str) -> None:
        async with self._lock:
            client = self._clients.pop(client_id, None)
            q = self._queues.pop(client_id, None)
            if q is not None:
                await q.put(None)
            if client:
                for room in client.get("rooms", []):
                    room_clients = self._rooms.get(room)
                    if room_clients:
                        room_clients.discard(client_id)
                        if not room_clients:
                            self._rooms.pop(room, None)

    async def event_stream(self, client_id: str) -> AsyncGenerator[str, None]:
        q = self._queues.get(client_id)
        if q is None:
            return
        try:
            while True:
                msg = await q.get()
                if msg is None:
                    break
                lines = []
                if msg.event:
                    lines.append(f"event: {msg.event}")
                if msg.id:
                    lines.append(f"id: {msg.id}")
                    self._clients[client_id]["last_event_id"] = msg.id
                if msg.retry is not None:
                    lines.append(f"retry: {msg.retry}")
                lines.append(f"data: {json.dumps(msg.data)}")
                lines.append("")
                yield "\n".join(lines)
                q.task_done()
        except asyncio.CancelledError:
            pass
        finally:
            await self.unsubscribe(client_id)

    async def send_event(
        self,
        event_type: str,
        data: dict[str, Any],
        room: str | None = None,
    ) -> int:
        msg = SSEMessage(event=event_type, data=data)
        async with self._lock:
            if room:
                client_ids = list(self._rooms.get(room, set()))
            else:
                client_ids = list(self._queues.keys())
        sent = 0
        for cid in client_ids:
            q = self._queues.get(cid)
            if q is not None:
                try:
                    await q.put(msg)
                    sent += 1
                except Exception:
                    logger.warning("Failed to enqueue event for SSE client %s", cid)
        return sent

    def get_stats(self) -> dict:
        return {
            "total_clients": len(self._clients),
            "total_rooms": len(self._rooms),
            "rooms": {room: len(clients) for room, clients in self._rooms.items()},
        }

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
                    EventCategory.NOTIFICATION,
                ]
            ):
                room = event.data.get("tower_id") or event.data.get("room")
                await self.send_event(
                    event_type=f"{event.category.value}.{event.type}",
                    data=event.data,
                    room=room,
                )
        except ImportError:
            logger.warning("Event bus not available, SSE event integration disabled")


_manager: SSEManager | None = None


def get_sse_manager() -> SSEManager:
    global _manager
    if _manager is None:
        _manager = SSEManager()
    return _manager
