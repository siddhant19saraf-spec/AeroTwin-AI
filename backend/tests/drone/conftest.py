"""Shared fixtures for drone tests."""

from unittest.mock import AsyncMock, MagicMock

import pytest


class MockMAVSDKSystem:
    """Mock MAVSDK System for testing."""

    def __init__(self):
        self.action = MagicMock()
        self.action.arm = AsyncMock()
        self.action.disarm = AsyncMock()
        self.action.takeoff = AsyncMock()
        self.action.land = AsyncMock()
        self.action.return_to_launch = AsyncMock()
        self.action.hold = AsyncMock()
        self.action.kill = AsyncMock()
        self.action.set_return_to_launch_altitude = AsyncMock()

        self.mission = MagicMock()
        self.mission.upload_mission = AsyncMock()
        self.mission.download_mission = AsyncMock()
        self.mission.start_mission = AsyncMock()
        self.mission.pause_mission = AsyncMock()
        self.mission.clear_mission = AsyncMock()
        self.mission.mission_progress = AsyncMock(return_value=MagicMock(current=1, total=5))

        self.telemetry = MagicMock()
        self.telemetry.position = MagicMock()
        self.telemetry.health = MagicMock()
        self.telemetry.battery = MagicMock()
        self.telemetry.velocity_ned = MagicMock()
        self.telemetry.heading = MagicMock()
        self.telemetry.status_text = MagicMock()
        self.telemetry.armed = MagicMock()
        self.telemetry.flight_mode = MagicMock()
        self.telemetry.gps_info = MagicMock()
        self.telemetry.attitude_euler = MagicMock()
        self.telemetry.actuator_control_target = MagicMock()

        self.core = MagicMock()
        self.core.connection_state = MagicMock()
        self.core.disconnect = AsyncMock()

    async def connect(self, system_address: str = ""):
        pass


@pytest.fixture
def mock_mavsdk():
    return MockMAVSDKSystem()
