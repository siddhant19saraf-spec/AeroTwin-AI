"""Tests for the CaptureService."""

import pytest

from app.camera.capture_service import CaptureService, get_capture_service
from app.camera.models import CaptureMode, CaptureRequest, MediaType


@pytest.fixture
async def capture_svc():
    svc = CaptureService()
    return svc


@pytest.mark.asyncio
async def test_manual_capture(capture_svc):
    result = await capture_svc.capture(CaptureRequest(mode=CaptureMode.MANUAL))
    assert result.success is True
    assert result.media_id is not None
    assert result.media is not None
    assert result.media.media_type == MediaType.IMAGE


@pytest.mark.asyncio
async def test_capture_with_mission_id(capture_svc):
    result = await capture_svc.capture(CaptureRequest(
        mode=CaptureMode.MANUAL,
        mission_id="test-mission-123",
    ))
    assert result.success is True
    assert result.media.metadata.mission_id == "test-mission-123"


@pytest.mark.asyncio
async def test_burst_capture(capture_svc):
    results = await capture_svc.capture_burst(CaptureRequest(
        mode=CaptureMode.BURST,
        burst_count=3,
    ))
    assert len(results) == 3
    assert all(r.success for r in results)


@pytest.mark.asyncio
async def test_auto_capture_start_stop(capture_svc):
    await capture_svc.start_auto_capture()
    assert capture_svc._auto_capture_enabled is True
    await capture_svc.stop_auto_capture()
    assert capture_svc._auto_capture_enabled is False


@pytest.mark.asyncio
async def test_emergency_capture(capture_svc):
    result = await capture_svc.capture_emergency()
    assert result.success is True
    assert result.media is not None


@pytest.mark.asyncio
async def test_waypoint_triggered_capture(capture_svc):
    result = await capture_svc.capture_waypoint_trigger("mission-1", 3)
    assert result.success is True
    assert result.media.metadata.waypoint_index == 3
    assert result.media.metadata.mission_id == "mission-1"


@pytest.mark.asyncio
async def test_time_based_capture(capture_svc):
    result = await capture_svc.capture_time_based("mission-1", interval_s=1.0)
    assert result.success is True
    assert result.media.metadata.capture_mode == CaptureMode.TIME_BASED


@pytest.mark.asyncio
async def test_recording_start_stop(capture_svc):
    recording_id = await capture_svc.start_recording("mission-1")
    assert recording_id is not None
    result = await capture_svc.stop_recording(recording_id)
    assert result.success is True
    assert result.media is not None
    assert result.media.media_type == MediaType.VIDEO


@pytest.mark.asyncio
async def test_stop_nonexistent_recording(capture_svc):
    result = await capture_svc.stop_recording("nonexistent")
    assert result.success is False
    assert result.error == "Recording not found"


@pytest.mark.asyncio
async def test_capture_metadata_populated(capture_svc):
    result = await capture_svc.capture(CaptureRequest(mode=CaptureMode.MANUAL))
    meta = result.media.metadata
    assert meta.timestamp is not None
    assert meta.capture_mode == CaptureMode.MANUAL


def test_get_capture_service_singleton():
    s1 = get_capture_service()
    s2 = get_capture_service()
    assert s1 is s2


@pytest.mark.asyncio
async def test_capture_with_waypoint_index(capture_svc):
    result = await capture_svc.capture(CaptureRequest(
        mode=CaptureMode.WAYPOINT,
        waypoint_index=5,
    ))
    assert result.success is True
    assert result.media.metadata.waypoint_index == 5
