"""Tests for the inference queue manager."""

import os
import tempfile

import pytest

from app.vision.models.enums import QueueStatus
from app.vision.queue.queue_manager import QueueManager, get_queue_manager


@pytest.fixture
def queue():
    qm = QueueManager()
    return qm


@pytest.fixture
def temp_image():
    tmp = tempfile.NamedTemporaryFile(suffix=".jpg", mode="w", delete=False)
    tmp.write("fake image data")
    tmp.close()
    yield tmp.name
    os.unlink(tmp.name)


@pytest.mark.asyncio
async def test_enqueue(queue, temp_image):
    item = await queue.enqueue(temp_image, "test.jpg")
    assert item is not None
    assert item.status == QueueStatus.queued
    assert item.image_path == temp_image


@pytest.mark.asyncio
async def test_enqueue_with_metadata(queue, temp_image):
    item = await queue.enqueue(
        temp_image, "test.jpg",
        mission_id="mission-1",
        tower_id="tower-1",
        detector="yolo",
    )
    assert item.mission_id == "mission-1"
    assert item.tower_id == "tower-1"
    assert item.detector == "yolo"


@pytest.mark.asyncio
async def test_get_queue_status_empty(queue):
    status = queue.get_queue_status()
    assert status.total == 0
    assert status.queued == 0
    assert status.processing == 0
    assert status.completed == 0
    assert status.failed == 0


@pytest.mark.asyncio
async def test_get_queue_status_after_enqueue(queue, temp_image):
    await queue.enqueue(temp_image, "test.jpg")
    status = queue.get_queue_status()
    assert status.total == 1
    assert status.queued == 1


@pytest.mark.asyncio
async def test_cancel_job(queue, temp_image):
    item = await queue.enqueue(temp_image, "test.jpg")
    success = queue.cancel_job(item.queue_id)
    assert success is True
    status = queue.get_queue_status()
    cancelled = [i for i in status.items if i.status == QueueStatus.cancelled]
    assert len(cancelled) >= 1


@pytest.mark.asyncio
async def test_cancel_nonexistent_job(queue):
    success = queue.cancel_job("nonexistent")
    assert success is False


@pytest.mark.asyncio
async def test_get_cached_result_empty(queue):
    result = queue.get_cached_result("nonexistent")
    assert result is None


@pytest.mark.asyncio
async def test_clear_cache(queue):
    queue.clear_cache()
    assert len(queue._results_cache) == 0


def test_get_queue_manager_singleton():
    q1 = get_queue_manager()
    q2 = get_queue_manager()
    assert q1 is q2


@pytest.mark.asyncio
async def test_start_stop(queue):
    await queue.start()
    assert queue._running is True
    await queue.stop()
    assert queue._running is False
