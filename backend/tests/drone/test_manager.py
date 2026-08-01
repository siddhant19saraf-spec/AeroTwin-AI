"""Tests for the DroneManager service."""


import pytest

from app.drone.manager import DroneManager, get_drone_manager
from app.drone.models import ConnectionState


@pytest.fixture
async def manager():
    mgr = DroneManager()
    await mgr.initialize()
    return mgr


@pytest.mark.asyncio
async def test_initialize_creates_default_drone(manager):
    assert manager.drone_count == 1
    assert "default" in manager._drones


@pytest.mark.asyncio
async def test_initial_connection_state(manager):
    state = manager.get_connection_state("default")
    assert state == ConnectionState.DISCONNECTED


@pytest.mark.asyncio
async def test_connect_simulated(manager):
    success = await manager.connect("default")
    assert success is True
    assert manager.is_connected is True


@pytest.mark.asyncio
async def test_disconnect(manager):
    await manager.connect("default")
    assert manager.is_connected is True
    await manager.disconnect("default")
    assert manager.is_connected is False


@pytest.mark.asyncio
async def test_get_drone_info(manager):
    info = manager.get_drone_info("default")
    assert info.id is not None
    assert info.connected is False


@pytest.mark.asyncio
async def test_get_telemetry(manager):
    telem = manager.get_telemetry("default")
    assert telem.drone_id is not None
    assert telem.latitude == 0.0


@pytest.mark.asyncio
async def test_get_connected_drones_empty_initially(manager):
    connected = manager.get_connected_drones()
    assert connected == []


@pytest.mark.asyncio
async def test_get_connected_drones_after_connect(manager):
    await manager.connect("default")
    connected = manager.get_connected_drones()
    assert "default" in connected


@pytest.mark.asyncio
async def test_disconnect_all(manager):
    await manager.connect("default")
    assert manager.is_connected is True
    await manager.disconnect_all()
    assert manager.is_connected is False


@pytest.mark.asyncio
async def test_reconnect_when_connected(manager):
    await manager.connect("default")
    result = await manager.reconnect("default")
    assert result is True


@pytest.mark.asyncio
async def test_reconnect_when_disconnected(manager):
    result = await manager.reconnect("default")
    assert result is True


@pytest.mark.asyncio
async def test_get_health(manager):
    health = manager.get_health("default")
    assert health is not None


@pytest.mark.asyncio
async def test_connection_history_after_connect(manager):
    await manager.connect("default")
    await manager.disconnect("default")
    history = manager.get_connection_history()
    assert len(history) >= 2


@pytest.mark.asyncio
async def test_connection_history_events_types(manager):
    await manager.connect("default")
    await manager.disconnect("default")
    history = manager.get_connection_history()
    events = [e.event_type for e in history]
    assert "drone.connected" in events or "drone.connect_failed" in events
    assert "drone.disconnected" in events


@pytest.mark.asyncio
async def test_discover_returns_list(manager):
    results = await manager.discover(timeout=1.0)
    assert isinstance(results, list)


@pytest.mark.asyncio
async def test_connection_quality_score(manager):
    score = manager._compute_connection_quality("default")
    assert 0 <= score <= 100


@pytest.mark.asyncio
async def test_get_drone_unknown_id_returns_none(manager):
    drone = manager.get_drone("nonexistent")
    assert drone is None


@pytest.mark.asyncio
async def test_initialize_idempotent(manager):
    await manager.initialize()
    assert manager.drone_count == 1


def test_get_drone_manager_singleton():
    m1 = get_drone_manager()
    m2 = get_drone_manager()
    assert m1 is m2
