"""Tests for the sync event service."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.twin.sync.event_service import SyncEventService


@pytest.fixture
def service():
    engine = AsyncMock()
    svc = SyncEventService(engine=engine)
    return svc


class TestSyncEventService:
    @pytest.mark.asyncio
    async def test_start_stop(self, service):
        with patch("app.events.bus.get_event_bus") as mock_bus:
            bus = MagicMock()
            mock_bus.return_value = bus
            await service.start()
            assert service._running is True
            assert bus.subscribe.call_count >= 1
            await service.stop()
            assert service._running is False
            assert bus.unsubscribe.call_count >= 1

    @pytest.mark.asyncio
    async def test_vision_completed_triggers_sync(self, service):
        with patch("app.events.bus.get_event_bus") as mock_bus:
            bus = MagicMock()
            mock_bus.return_value = bus
            await service.start()
            handler = bus.subscribe.call_args[0][1]
            await handler({
                "tower_id": "550e8400-e29b-41d4-a716-446655440000",
                "defects": [{"severity": "critical"}],
                "detection_count": 1,
            })
            service._engine.sync.assert_called_once()

    @pytest.mark.asyncio
    async def test_vision_completed_no_tower_id(self, service):
        with patch("app.events.bus.get_event_bus") as mock_bus:
            bus = MagicMock()
            mock_bus.return_value = bus
            await service.start()
            handler = bus.subscribe.call_args[0][1]
            await handler({"defects": []})
            service._engine.sync.assert_not_called()

    @pytest.mark.asyncio
    async def test_mission_completed_triggers_sync(self, service):
        with patch("app.events.bus.get_event_bus") as mock_bus:
            bus = MagicMock()
            mock_bus.return_value = bus
            await service.start()
            mission_handler = None
            for call in bus.subscribe.call_args_list:
                if call[0][0] == "mission.completed":
                    mission_handler = call[0][1]
                    break
            assert mission_handler is not None
            await mission_handler({"tower_id": "550e8400-e29b-41d4-a716-446655440000"})
            service._engine.sync.assert_called_once()

    @pytest.mark.asyncio
    async def test_maintenance_completed_triggers_sync(self, service):
        with patch("app.events.bus.get_event_bus") as mock_bus:
            bus = MagicMock()
            mock_bus.return_value = bus
            await service.start()
            handler = None
            for call in bus.subscribe.call_args_list:
                if call[0][0] == "maintenance.completed":
                    handler = call[0][1]
                    break
            assert handler is not None
            await handler({"tower_id": "550e8400-e29b-41d4-a716-446655440000"})
            service._engine.sync.assert_called_once()

    @pytest.mark.asyncio
    async def test_manual_update_triggers_sync(self, service):
        with patch("app.events.bus.get_event_bus") as mock_bus:
            bus = MagicMock()
            mock_bus.return_value = bus
            await service.start()
            handler = None
            for call in bus.subscribe.call_args_list:
                if call[0][0] == "twin.manual_update":
                    handler = call[0][1]
                    break
            assert handler is not None
            await handler({
                "tower_id": "550e8400-e29b-41d4-a716-446655440000",
                "defects": [],
                "created_by_agent": "test",
            })
            service._engine.sync.assert_called_once()
