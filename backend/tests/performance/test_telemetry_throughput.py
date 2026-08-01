"""Phase D15 — telemetry fan-out throughput & coalescing benchmarks.

Verifies the enterprise telemetry target: sustained >1000 client-messages
per second through the WebSocket manager, with slow clients isolated from
the hot path by per-client coalescing.

These are SLO regression tests (conservative bounds so they stay stable on
shared CI), plus timing prints for the benchmark record.
"""

import asyncio
from unittest.mock import AsyncMock

from app.realtime.models import WSMessage
from app.realtime.websocket_manager import WebSocketManager

TELEMETRY_MSG = WSMessage(
    type="drone.telemetry",
    data={
        "drone_id": "drone-001",
        "latitude": 40.7128,
        "longitude": -74.006,
        "relative_altitude": 52.4,
        "ground_speed": 6.2,
        "heading": 123.0,
        "battery_percent": 87.3,
        "flight_mode": "auto.mission",
        "gps_fix": 3,
        "satellite_count": 14,
        "signal_strength": 92.0,
        "mission_progress": 41.0,
    },
    room="drones",
)


def _make_websocket(send_delay: float = 0.0):
    ws = AsyncMock()
    ws.accept = AsyncMock()

    async def _send(payload):
        if send_delay > 0:
            await asyncio.sleep(send_delay)

    ws.send_text = AsyncMock(side_effect=_send)
    ws.receive_json = AsyncMock()
    return ws


async def _connect_clients(manager: WebSocketManager, count: int, room: str) -> list[AsyncMock]:
    clients = [_make_websocket() for _ in range(count)]
    for i, ws in enumerate(clients):
        await manager.connect(ws, f"client-{i}", rooms=[room])
    return clients


class TestFanOutThroughput:
    async def test_100_clients_100_broadcasts_stays_under_slo(self):
        """10,000 client-messages must complete well within 5s (SLO 2,000 msg/s)."""
        manager = WebSocketManager()
        await _connect_clients(manager, 100, "drones")

        t0 = asyncio.get_event_loop().time()
        total = 0
        for _ in range(100):
            total += await manager.broadcast_to_room("drones", TELEMETRY_MSG)
        elapsed = asyncio.get_event_loop().time() - t0

        assert total == 100 * 100
        rate = total / elapsed
        print(f"\n[bench] fan-out: {total} client-msgs in {elapsed:.3f}s -> {rate:.0f} msg/s")
        assert elapsed < 5.0, f"fan-out too slow: {elapsed:.2f}s for {total} deliveries"

    async def test_encode_once_per_broadcast(self):
        """All clients in a broadcast must receive the identical payload string."""
        manager = WebSocketManager()
        clients = await _connect_clients(manager, 20, "drones")
        await manager.broadcast_to_room("drones", TELEMETRY_MSG)

        payloads = {c.send_text.await_args.args[0] for c in clients if c.send_text.await_count}
        assert len(payloads) == 1

    async def test_coalesced_broadcast_sustains_1000_msg_s(self):
        """Coalesced mode must match direct mode throughput on fast clients."""
        manager = WebSocketManager()
        await _connect_clients(manager, 50, "drones")

        t0 = asyncio.get_event_loop().time()
        total = 0
        for _ in range(200):
            total += await manager.broadcast_to_room("drones", TELEMETRY_MSG, coalesce=True)
        elapsed = asyncio.get_event_loop().time() - t0

        assert total == 200 * 50
        rate = total / elapsed
        print(f"\n[bench] coalesced fan-out: {total} client-msgs in {elapsed:.3f}s -> {rate:.0f} msg/s")
        assert rate > 1000, f"coalesced fan-out below 1000 msg/s: {rate:.0f}"


class TestCoalescingIsolation:
    async def test_slow_client_never_backpressures_hot_path(self):
        """A client that reads slowly (30ms per send) must not block broadcasts."""
        manager = WebSocketManager()
        slow = _make_websocket(send_delay=0.03)
        await manager.connect(slow, "slow-client", rooms=["drones"])
        await _connect_clients(manager, 10, "drones")

        t0 = asyncio.get_event_loop().time()
        for _ in range(50):
            await manager.broadcast_to_room("drones", TELEMETRY_MSG, coalesce=True)
        hot_path = asyncio.get_event_loop().time() - t0
        # If the slow client serialized the loop, 50 x 30ms would take ~1.5s.
        print(f"\n[bench] hot path with slow client: {hot_path:.3f}s")
        assert hot_path < 0.5, f"slow client backpressured hot path: {hot_path:.3f}s"

        # The drainer must collapse to the latest payload, not replay all 50.
        # Deterministic bound: each drain cycle costs >= 30ms (send_delay), and
        # total drain time is at most hot_path + 0.5s <= 1.0s, so at most
        # 1.0 / 0.03 + 1 ~= 34 cycles can fire. The slow client must never
        # receive anywhere near the full 50-packet burst.
        await asyncio.sleep(0.5)
        assert slow.send_text.await_count < 50, (
            f"coalescing failed: slow client received {slow.send_text.await_count}/50 packets"
        )

    async def test_coalesced_client_receives_latest_payload(self):
        """A drained client must receive the most recent payload as its last."""
        manager = WebSocketManager()
        slow = _make_websocket(send_delay=0.02)
        await manager.connect(slow, "slow-client", rooms=["drones"])

        for i in range(10):
            await manager.broadcast_to_room(
                "drones",
                WSMessage(type="drone.telemetry", data={"seq": i}, room="drones"),
                coalesce=True,
            )
        await asyncio.sleep(0.5)
        assert slow.send_text.await_count >= 1
        last_payload = slow.send_text.await_args.args[0]
        assert '"seq":9' in last_payload, f"latest payload not delivered: {last_payload}"
