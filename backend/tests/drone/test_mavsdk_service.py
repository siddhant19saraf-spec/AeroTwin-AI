"""Tests for the MAVSDK drone communication service."""

from unittest.mock import AsyncMock, patch

import pytest

from app.drone.mavsdk_service import MAVSDKService
from app.drone.models import (
    ConnectionState,
    DroneInfo,
    TelemetryPacket,
    Waypoint,
)


@pytest.fixture
def service():
    svc = MAVSDKService()
    return svc


@pytest.mark.asyncio
async def test_initialization_no_mavsdk(service):
    with patch.object(service, '_mavsdk_available', False):
        result = await service.initialize()
        assert result is False
        assert service._mavsdk_available is False


@pytest.mark.asyncio
async def test_simulate_connect(service):
    await service._simulate_connect()
    assert service._connection_state == ConnectionState.CONNECTED
    assert service._drone_info.connected is True
    assert service._drone_info.model == "Simulated Drone"
    assert service._drone_info.id == "sim-001"


@pytest.mark.asyncio
async def test_connect_no_mavsdk_falls_back_to_sim(service):
    service._mavsdk_available = False
    result = await service.connect()
    assert result is True
    assert service._connection_state == ConnectionState.CONNECTED


@pytest.mark.asyncio
async def test_disconnect(service):
    await service._simulate_connect()
    assert service._connection_state == ConnectionState.CONNECTED
    await service.disconnect()
    assert service._connection_state == ConnectionState.DISCONNECTED
    assert service._drone_info.connected is False


@pytest.mark.asyncio
async def test_initial_connection_state(service):
    assert service.get_connection_state() == ConnectionState.DISCONNECTED
    assert service.is_connected() is False


@pytest.mark.asyncio
async def test_state_machine_transitions(service):
    assert service.get_connection_state() == ConnectionState.DISCONNECTED
    await service._simulate_connect()
    assert service.get_connection_state() == ConnectionState.CONNECTED
    await service.disconnect()
    assert service.get_connection_state() == ConnectionState.DISCONNECTED


@pytest.mark.asyncio
async def test_telemetry_packet_populated_during_sim(service):
    await service._simulate_connect()
    await service._notify_telemetry()
    telemetry = service.get_telemetry()
    assert isinstance(telemetry, TelemetryPacket)
    assert telemetry.drone_id == "sim-001"


@pytest.mark.asyncio
async def test_telemetry_listener_notified(service):
    listener = AsyncMock()
    service.on_telemetry(listener)
    await service._simulate_connect()
    await service._notify_telemetry()
    listener.assert_called_once()
    args = listener.call_args[0]
    assert isinstance(args[0], TelemetryPacket)


@pytest.mark.asyncio
async def test_status_listener_notified(service):
    listener = AsyncMock()
    service.on_status_change(listener)
    await service._notify_status_change()
    listener.assert_called_once()
    args = listener.call_args[0]
    assert isinstance(args[0], DroneInfo)


@pytest.mark.asyncio
async def test_get_health_returns_health_object(service):
    health = service.get_health()
    assert health is not None
    assert hasattr(health, 'latency_ms')
    assert hasattr(health, 'packet_loss_percent')
    assert hasattr(health, 'telemetry_rate_hz')
    assert hasattr(health, 'warnings')
    assert hasattr(health, 'critical_errors')


@pytest.mark.asyncio
async def test_arm_simulated(service):
    await service._simulate_connect()
    result = await service.arm()
    assert result is True
    assert service._drone_info.armed is True


@pytest.mark.asyncio
async def test_disarm_simulated(service):
    await service._simulate_connect()
    await service.arm()
    result = await service.disarm()
    assert result is True
    assert service._drone_info.armed is False


@pytest.mark.asyncio
async def test_upload_mission_simulated(service):
    await service._simulate_connect()
    wps = [
        Waypoint(latitude=40.7128, longitude=-74.006, altitude_m=50.0),
        Waypoint(latitude=40.7138, longitude=-74.007, altitude_m=60.0),
    ]
    result = await service.upload_mission(wps)
    assert result is True
    assert service._mission_status.total_waypoints == 2


@pytest.mark.asyncio
async def test_start_mission_simulated(service):
    await service._simulate_connect()
    result = await service.start_mission()
    assert result is True
    assert service._mission_status.state == "active"


@pytest.mark.asyncio
async def test_pause_mission_simulated(service):
    await service._simulate_connect()
    await service.start_mission()
    result = await service.pause_mission()
    assert result is True
    assert service._mission_status.state == "paused"


@pytest.mark.asyncio
async def test_disconnect_without_connect_does_not_raise(service):
    try:
        await service.disconnect()
    except Exception as e:
        pytest.fail(f"Disconnect without connect raised: {e}")


@pytest.mark.asyncio
async def test_reconnect_loop_exhausted(service):
    service._mavsdk_available = False
    service._connection_state = ConnectionState.LOST
    service._drone_info.connected = False
    await service._reconnect_loop()
    assert service._connection_state == ConnectionState.LOST


@pytest.mark.asyncio
async def test_connection_state_enum_values():
    assert ConnectionState.DISCONNECTED.value == "disconnected"
    assert ConnectionState.CONNECTING.value == "connecting"
    assert ConnectionState.CONNECTED.value == "connected"
    assert ConnectionState.DISCONNECTING.value == "disconnecting"
    assert ConnectionState.RECONNECTING.value == "reconnecting"
    assert ConnectionState.LOST.value == "lost"


@pytest.mark.asyncio
async def test_health_tracking_updates(service):
    await service._simulate_connect()
    service._update_health_tracking()
    service._update_health_tracking()
    assert service._packets_since_last_check == 2
    assert len(service._packet_timestamps) == 2


@pytest.mark.asyncio
async def test_compute_health_metrics(service):
    await service._simulate_connect()
    for _ in range(10):
        service._update_health_tracking()
    service._compute_health_metrics(__import__('time').time())
    assert service._telemetry_health.packets_received > 0
    assert service._drone_info.connection_quality > 0
