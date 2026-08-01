"""Tests for the CameraService."""

import pytest

from app.camera.camera_service import CameraService, get_camera_service
from app.camera.models import (
    CameraSettingsModel,
    CameraStatus,
)


@pytest.fixture
async def camera_svc():
    svc = CameraService()
    await svc.initialize()
    return svc


@pytest.mark.asyncio
async def test_initialize(camera_svc):
    assert camera_svc._initialized is True
    assert "default" in camera_svc._cameras


@pytest.mark.asyncio
async def test_get_camera(camera_svc):
    cam = camera_svc.get_camera("default")
    assert cam is not None
    assert cam.id == "default"
    assert cam.connected is True


@pytest.mark.asyncio
async def test_get_all_cameras(camera_svc):
    cameras = camera_svc.get_all_cameras()
    assert len(cameras) >= 1


@pytest.mark.asyncio
async def test_discover_cameras(camera_svc):
    discovered = await camera_svc.discover_cameras()
    assert len(discovered) >= 1
    assert any(c.id == "default" for c in discovered)


@pytest.mark.asyncio
async def test_get_camera_settings(camera_svc):
    settings = camera_svc.get_camera_settings("default")
    assert settings is not None
    assert settings.resolution_width == 3840


@pytest.mark.asyncio
async def test_update_camera_settings(camera_svc):
    new_settings = CameraSettingsModel(resolution_width=1920, resolution_height=1080, frame_rate=60)
    success = camera_svc.update_camera_settings("default", new_settings)
    assert success is True
    updated = camera_svc.get_camera_settings("default")
    assert updated.resolution_width == 1920
    assert updated.resolution_height == 1080
    assert updated.frame_rate == 60


@pytest.mark.asyncio
async def test_get_camera_health(camera_svc):
    health = camera_svc.get_camera_health("default")
    assert health is not None
    assert health.camera_id == "default"
    assert health.connected is True


@pytest.mark.asyncio
async def test_get_storage_usage(camera_svc):
    usage = camera_svc.get_storage_usage()
    assert usage.total_bytes > 0
    assert usage.quota_bytes > 0
    assert usage.quota_percent >= 0


@pytest.mark.asyncio
async def test_get_nonexistent_camera(camera_svc):
    cam = camera_svc.get_camera("nonexistent")
    assert cam is None


@pytest.mark.asyncio
async def test_camera_status_enum():
    assert CameraStatus.DISCONNECTED.value == "disconnected"
    assert CameraStatus.CONNECTED.value == "connected"
    assert CameraStatus.CAPTURING.value == "capturing"
    assert CameraStatus.RECORDING.value == "recording"


@pytest.mark.asyncio
async def test_get_events(camera_svc):
    events = camera_svc.get_events()
    assert isinstance(events, list)


def test_get_camera_service_singleton():
    s1 = get_camera_service()
    s2 = get_camera_service()
    assert s1 is s2


@pytest.mark.asyncio
async def test_shutdown(camera_svc):
    task = camera_svc._health_task
    await camera_svc.shutdown()
    assert camera_svc._health_task is None or task.cancelled() or task.done()


@pytest.mark.asyncio
async def test_increment_capture(camera_svc):
    camera_svc.increment_capture(success=True)
    assert camera_svc._capture_count >= 1
