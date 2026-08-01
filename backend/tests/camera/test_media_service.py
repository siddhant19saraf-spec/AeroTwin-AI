"""Tests for the MediaService."""

import pytest

from app.camera.media_service import MediaService, get_media_service
from app.camera.models import (
    CaptureMode,
    MediaFilterParams,
    MediaInfo,
    MediaMetadata,
    MediaStatus,
    MediaType,
)


@pytest.fixture
async def media_svc():
    svc = MediaService()
    await svc.initialize()
    return svc


def _make_media(media_id: str, mission_id: str | None = None) -> MediaInfo:
    return MediaInfo(
        id=media_id,
        media_type=MediaType.IMAGE,
        status=MediaStatus.READY,
        filename=f"{media_id}.jpg",
        original_filename=f"{media_id}.jpg",
        file_path=f"/tmp/{media_id}.jpg",
        file_size_bytes=1024,
        format="jpg",
        metadata=MediaMetadata(
            mission_id=mission_id,
            capture_mode=CaptureMode.MANUAL,
            latitude=40.7128,
            longitude=-74.006,
        ),
    )


@pytest.mark.asyncio
async def test_register_media(media_svc):
    media = _make_media("test-1")
    result = media_svc.register_media(media)
    assert result.id == "test-1"
    assert result.status == MediaStatus.READY


@pytest.mark.asyncio
async def test_get_media(media_svc):
    media = _make_media("test-2")
    media_svc.register_media(media)
    result = media_svc.get_media("test-2")
    assert result is not None
    assert result.id == "test-2"


@pytest.mark.asyncio
async def test_get_nonexistent_media(media_svc):
    result = media_svc.get_media("nonexistent")
    assert result is None


@pytest.mark.asyncio
async def test_list_media(media_svc):
    media_svc.register_media(_make_media("list-1", "mission-a"))
    media_svc.register_media(_make_media("list-2", "mission-a"))
    media_svc.register_media(_make_media("list-3", "mission-b"))
    result = media_svc.list_media(MediaFilterParams())
    assert result.total >= 3
    assert result.page == 1


@pytest.mark.asyncio
async def test_list_media_filter_by_mission(media_svc):
    media_svc.register_media(_make_media("filter-1", "mission-x"))
    media_svc.register_media(_make_media("filter-2", "mission-y"))
    result = media_svc.list_media(MediaFilterParams(mission_id="mission-x"))
    assert result.total == 1


@pytest.mark.asyncio
async def test_delete_media_soft(media_svc):
    media = _make_media("delete-1")
    media_svc.register_media(media)
    success = media_svc.delete_media("delete-1", permanent=False)
    assert success is True
    deleted = media_svc.get_media("delete-1")
    assert deleted.status == MediaStatus.DELETED


@pytest.mark.asyncio
async def test_delete_media_permanent(media_svc):
    media = _make_media("delete-2")
    media_svc.register_media(media)
    success = media_svc.delete_media("delete-2", permanent=True)
    assert success is True
    assert media_svc.get_media("delete-2") is None


@pytest.mark.asyncio
async def test_get_mission_folders(media_svc):
    media_svc.register_media(_make_media("mf-1", "mission-1"))
    media_svc.register_media(_make_media("mf-2", "mission-1"))
    media_svc.register_media(_make_media("mf-3", "mission-2"))
    folders = media_svc.get_mission_folders()
    assert len(folders) >= 2


@pytest.mark.asyncio
async def test_get_media_by_mission(media_svc):
    media_svc.register_media(_make_media("mm-1", "mission-m"))
    media_svc.register_media(_make_media("mm-2", "mission-m"))
    media_list = media_svc.get_media_by_mission("mission-m")
    assert len(media_list) == 2


@pytest.mark.asyncio
async def test_generate_thumbnail(media_svc):
    media = _make_media("thumb-1")
    media_svc.register_media(media)
    thumb_path = media_svc.generate_thumbnail("thumb-1")
    assert thumb_path is not None
    updated = media_svc.get_media("thumb-1")
    assert updated.thumbnail_path is not None


@pytest.mark.asyncio
async def test_upload_media(media_svc):
    media = _make_media("upload-1")
    media_svc.register_media(media)
    success = await media_svc.upload_media("upload-1")
    assert success is True
    uploaded = media_svc.get_media("upload-1")
    assert uploaded.status == MediaStatus.UPLOADED


@pytest.mark.asyncio
async def test_upload_nonexistent_media(media_svc):
    success = await media_svc.upload_media("nonexistent")
    assert success is False


@pytest.mark.asyncio
async def test_update_metadata(media_svc):
    media = _make_media("meta-1")
    media_svc.register_media(media)
    updated = media_svc.update_metadata("meta-1", {"tags": ["test", "demo"]})
    assert updated is not None
    assert "test" in updated.tags


@pytest.mark.asyncio
async def test_list_media_pagination(media_svc):
    for i in range(15):
        media_svc.register_media(_make_media(f"page-{i}"))
    result = media_svc.list_media(MediaFilterParams(page=1, page_size=10))
    assert len(result.items) == 10
    assert result.total_pages == 2
    result2 = media_svc.list_media(MediaFilterParams(page=2, page_size=10))
    assert len(result2.items) == 5


def test_get_media_service_singleton():
    s1 = get_media_service()
    s2 = get_media_service()
    assert s1 is s2
