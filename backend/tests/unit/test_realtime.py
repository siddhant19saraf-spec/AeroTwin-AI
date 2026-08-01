"""Tests for the Real-Time communication module (WebSocket + SSE)."""

from unittest.mock import AsyncMock

import pytest

from app.realtime.models import SSEMessage, WSMessage
from app.realtime.sse_manager import SSEManager
from app.realtime.websocket_manager import WebSocketManager

# ── Fixtures ──────────────────────────────────────────────────────────────

@pytest.fixture
def ws_manager() -> WebSocketManager:
    return WebSocketManager()


@pytest.fixture
def sse_manager() -> SSEManager:
    return SSEManager()


@pytest.fixture
def ws_message() -> WSMessage:
    return WSMessage(type="test_event", data={"key": "value"}, room="test_room")


@pytest.fixture
def sse_message() -> SSEMessage:
    return SSEMessage(event="test_event", data={"key": "value"})


@pytest.fixture
def mock_websocket():
    ws = AsyncMock()
    ws.accept = AsyncMock()
    ws.send_json = AsyncMock()
    ws.receive_json = AsyncMock()
    return ws


# ── Model Tests ───────────────────────────────────────────────────────────


class TestWSMessage:
    def test_creation(self):
        msg = WSMessage(type="test", data={"a": 1})
        assert msg.type == "test"
        assert msg.data["a"] == 1
        assert msg.message_id is not None
        assert msg.timestamp is not None

    def test_with_room_and_correlation(self):
        msg = WSMessage(type="update", data={}, correlation_id="corr-1", room="tower:001")
        assert msg.correlation_id == "corr-1"
        assert msg.room == "tower:001"

    def test_defaults(self):
        msg = WSMessage(type="ping", data={})
        assert msg.type == "ping"
        assert msg.data == {}
        assert msg.room is None
        assert msg.correlation_id is None


class TestSSEMessage:
    def test_creation(self):
        msg = SSEMessage(event="update", data={"key": "val"})
        assert msg.event == "update"
        assert msg.data["key"] == "val"

    def test_with_id_and_retry(self):
        msg = SSEMessage(event="update", data={}, id="evt-1", retry=3000)
        assert msg.id == "evt-1"
        assert msg.retry == 3000

    def test_defaults(self):
        msg = SSEMessage(event="ping", data={})
        assert msg.id is None
        assert msg.retry is None


# ── WebSocketManager Tests ────────────────────────────────────────────────


class TestWebSocketManager:
    async def test_connect(self, ws_manager: WebSocketManager, mock_websocket):
        await ws_manager.connect(mock_websocket, "client-1", user_id="user-1", rooms=["room1"])
        assert "client-1" in ws_manager._connections
        info = ws_manager.get_connection_info("client-1")
        assert info is not None
        assert info.user_id == "user-1"
        assert "room1" in info.rooms
        assert "room1" in ws_manager._rooms

    async def test_disconnect(self, ws_manager: WebSocketManager, mock_websocket):
        await ws_manager.connect(mock_websocket, "client-1", rooms=["room1"])
        await ws_manager.disconnect("client-1")
        assert "client-1" not in ws_manager._connections
        assert "room1" not in ws_manager._rooms

    async def test_join_room(self, ws_manager: WebSocketManager, mock_websocket):
        await ws_manager.connect(mock_websocket, "client-1")
        await ws_manager.join_room("client-1", "new_room")
        info = ws_manager.get_connection_info("client-1")
        assert info is not None
        assert "new_room" in info.rooms
        assert "new_room" in ws_manager._rooms

    async def test_leave_room(self, ws_manager: WebSocketManager, mock_websocket):
        await ws_manager.connect(mock_websocket, "client-1", rooms=["room1", "room2"])
        await ws_manager.leave_room("client-1", "room1")
        info = ws_manager.get_connection_info("client-1")
        assert info is not None
        assert "room1" not in info.rooms
        assert "room2" in info.rooms

    async def test_get_room_clients(self, ws_manager: WebSocketManager, mock_websocket):
        await ws_manager.connect(mock_websocket, "client-1", rooms=["shared"])
        clients = ws_manager.get_room_clients("shared")
        assert "client-1" in clients

    async def test_get_active_rooms(self, ws_manager: WebSocketManager, mock_websocket):
        await ws_manager.connect(mock_websocket, "client-1", rooms=["alpha", "beta"])
        rooms = ws_manager.get_active_rooms()
        assert "alpha" in rooms
        assert "beta" in rooms

    async def test_get_stats(self, ws_manager: WebSocketManager, mock_websocket):
        await ws_manager.connect(mock_websocket, "client-1", rooms=["room_a"])
        stats = ws_manager.get_stats()
        assert stats["total_connections"] == 1
        assert stats["total_rooms"] == 1
        assert "room_a" in stats["rooms"]

    async def test_send_to_stale_connection(self, ws_manager: WebSocketManager, mock_websocket):
        mock_websocket.send_text.side_effect = Exception("Connection lost")
        await ws_manager.connect(mock_websocket, "client-1")
        msg = WSMessage(type="test", data={})
        result = await ws_manager.send_to_client("client-1", msg)
        assert result is False

    async def test_send_to_nonexistent(self, ws_manager: WebSocketManager):
        msg = WSMessage(type="test", data={})
        result = await ws_manager.send_to_client("nonexistent", msg)
        assert result is False

    async def test_broadcast_to_room(self, ws_manager: WebSocketManager, mock_websocket):
        await ws_manager.connect(mock_websocket, "client-1", rooms=["broadcast_room"])
        msg = WSMessage(type="broadcast", data={"msg": "hello"})
        sent = await ws_manager.broadcast_to_room("broadcast_room", msg)
        assert sent == 1

    async def test_broadcast_to_empty_room(self, ws_manager: WebSocketManager):
        msg = WSMessage(type="test", data={})
        sent = await ws_manager.broadcast_to_room("empty_room", msg)
        assert sent == 0

    async def test_broadcast_all(self, ws_manager: WebSocketManager, mock_websocket):
        await ws_manager.connect(mock_websocket, "client-1")
        msg = WSMessage(type="broadcast", data={})
        sent = await ws_manager.broadcast_all(msg)
        assert sent == 1

    async def test_disconnect_removes_from_rooms(self, ws_manager: WebSocketManager, mock_websocket):
        await ws_manager.connect(mock_websocket, "client-1", rooms=["shared"])
        await ws_manager.disconnect("client-1")
        clients = ws_manager.get_room_clients("shared")
        assert "client-1" not in clients

    async def test_get_connection_info_nonexistent(self, ws_manager: WebSocketManager):
        info = ws_manager.get_connection_info("nonexistent")
        assert info is None

    async def test_broadcast_to_rooms(self, ws_manager: WebSocketManager, mock_websocket):
        await ws_manager.connect(mock_websocket, "client-1", rooms=["a", "b"])
        ws2 = AsyncMock()
        ws2.send_json = AsyncMock()
        await ws_manager.connect(ws2, "client-2", rooms=["b"])
        msg = WSMessage(type="test", data={})
        sent = await ws_manager.broadcast_to_rooms(["a", "b"], msg)
        assert sent == 3

    async def test_leave_nonexistent_room(self, ws_manager: WebSocketManager, mock_websocket):
        await ws_manager.connect(mock_websocket, "client-1")
        await ws_manager.leave_room("client-1", "nonexistent")
        assert "nonexistent" not in ws_manager._rooms


# ── SSEManager Tests ──────────────────────────────────────────────────────


class TestSSEManager:
    async def test_subscribe(self, sse_manager: SSEManager):
        await sse_manager.subscribe("sse-1", rooms=["room1"])
        assert "sse-1" in sse_manager._clients
        assert "sse-1" in sse_manager._queues
        assert "room1" in sse_manager._rooms

    async def test_subscribe_no_rooms(self, sse_manager: SSEManager):
        await sse_manager.subscribe("sse-1")
        assert "sse-1" in sse_manager._clients
        assert sse_manager._clients["sse-1"]["rooms"] == []

    async def test_unsubscribe(self, sse_manager: SSEManager):
        await sse_manager.subscribe("sse-1", rooms=["room1"])
        await sse_manager.unsubscribe("sse-1")
        assert "sse-1" not in sse_manager._clients
        assert "sse-1" not in sse_manager._queues

    async def test_unsubscribe_removes_room(self, sse_manager: SSEManager):
        await sse_manager.subscribe("sse-1", rooms=["room1"])
        await sse_manager.subscribe("sse-2", rooms=["room1"])
        await sse_manager.unsubscribe("sse-1")
        assert "sse-1" not in sse_manager._clients
        assert "room1" in sse_manager._rooms
        await sse_manager.unsubscribe("sse-2")
        assert "room1" not in sse_manager._rooms

    async def test_event_stream_creation(self, sse_manager: SSEManager):
        await sse_manager.subscribe("sse-1")
        stream = sse_manager.event_stream("sse-1")
        assert stream is not None

    async def test_send_event_to_room(self, sse_manager: SSEManager):
        await sse_manager.subscribe("sse-1", rooms=["alerts"])
        sent = await sse_manager.send_event("alert", {"msg": "test"}, room="alerts")
        assert sent == 1

    async def test_send_event_to_all(self, sse_manager: SSEManager):
        await sse_manager.subscribe("sse-1")
        await sse_manager.subscribe("sse-2")
        sent = await sse_manager.send_event("update", {"msg": "broadcast"})
        assert sent == 2

    async def test_send_event_to_nonexistent_room(self, sse_manager: SSEManager):
        sent = await sse_manager.send_event("test", {}, room="ghost")
        assert sent == 0

    async def test_get_stats(self, sse_manager: SSEManager):
        await sse_manager.subscribe("sse-1", rooms=["stats_room"])
        stats = sse_manager.get_stats()
        assert stats["total_clients"] == 1
        assert stats["total_rooms"] == 1

    async def test_event_stream_yields_formatted_sse(self, sse_manager: SSEManager):
        await sse_manager.subscribe("sse-stream")
        msg = SSEMessage(event="update", data={"key": "val"}, id="evt-1", retry=3000)
        await sse_manager._queues["sse-stream"].put(msg)

        stream = sse_manager.event_stream("sse-stream")
        lines = []
        async for chunk in stream:
            lines.append(chunk)
            break

        assert any("event: update" in l for l in lines)
        assert any('data: {"key": "val"}' in l for l in lines)
        assert any("id: evt-1" in l for l in lines)
        assert any("retry: 3000" in l for l in lines)

    async def test_event_stream_stops_on_none(self, sse_manager: SSEManager):
        await sse_manager.subscribe("sse-end")
        await sse_manager._queues["sse-end"].put(None)
        stream = sse_manager.event_stream("sse-end")
        count = 0
        async for _ in stream:
            count += 1
        assert count == 0

    async def test_event_stream_nonexistent(self, sse_manager: SSEManager):
        stream = sse_manager.event_stream("nobody")
        count = 0
        async for _ in stream:
            count += 1
        assert count == 0

    async def test_send_event_multiple_rooms(self, sse_manager: SSEManager):
        await sse_manager.subscribe("sse-a", rooms=["common"])
        await sse_manager.subscribe("sse-b", rooms=["common"])
        sent = await sse_manager.send_event("update", {"msg": "hi"}, room="common")
        assert sent == 2
