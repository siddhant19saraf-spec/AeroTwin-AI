"""Media management — upload, download, list, delete, thumbnails, mission folders, retention."""

import asyncio
import os
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from typing import Any

import structlog

from app.camera.camera_service import get_camera_service
from app.camera.config import camera_settings
from app.camera.models import (
    MediaFilterParams,
    MediaInfo,
    MediaListResponse,
    MediaMissionFolder,
    MediaStatus,
    MediaType,
    StorageUsage,
)

logger = structlog.get_logger(__name__)


class MediaService:
    """Enterprise media management — storage, retrieval, cleanup."""

    def __init__(self):
        self._media_library: dict[str, MediaInfo] = {}
        self._listeners: list = []
        self._retention_task: asyncio.Task | None = None

    async def initialize(self):
        os.makedirs(camera_settings.media_storage_path, exist_ok=True)
        self._retention_task = asyncio.create_task(self._retention_loop())
        logger.info("media_service_initialized")

    async def shutdown(self):
        if self._retention_task:
            self._retention_task.cancel()
            try:
                await self._retention_task
            except asyncio.CancelledError:
                pass

    def register_media(self, media: MediaInfo) -> MediaInfo:
        """Register captured media in the library."""
        media.status = MediaStatus.READY
        media.updated_at = datetime.now(UTC).isoformat()
        self._media_library[media.id] = media
        return media

    def get_media(self, media_id: str) -> MediaInfo | None:
        return self._media_library.get(media_id)

    def list_media(self, filters: MediaFilterParams) -> MediaListResponse:
        items = list(self._media_library.values())
        if filters.media_type:
            items = [m for m in items if m.media_type == filters.media_type]
        if filters.mission_id:
            items = [m for m in items if m.metadata.mission_id == filters.mission_id]
        if filters.drone_id:
            items = [m for m in items if m.metadata.drone_id == filters.drone_id]
        if filters.capture_mode:
            items = [m for m in items if m.metadata.capture_mode == filters.capture_mode]
        if filters.status:
            items = [m for m in items if m.status == filters.status]
        if filters.search:
            search_lower = filters.search.lower()
            items = [m for m in items if search_lower in m.filename.lower() or search_lower in m.original_filename.lower()]
        if filters.tags:
            items = [m for m in items if any(t in (m.tags or []) for t in filters.tags)]
        reverse = filters.sort_order == "desc"
        items.sort(key=lambda m: getattr(m, filters.sort_by, m.created_at) or "", reverse=reverse)
        total = len(items)
        start = (filters.page - 1) * filters.page_size
        end = start + filters.page_size
        page_items = items[start:end]
        return MediaListResponse(
            items=page_items,
            total=total,
            page=filters.page,
            page_size=filters.page_size,
            total_pages=max(1, (total + filters.page_size - 1) // filters.page_size),
        )

    def delete_media(self, media_id: str, permanent: bool = False) -> bool:
        media = self._media_library.get(media_id)
        if not media:
            return False
        if permanent:
            if os.path.exists(media.file_path):
                os.remove(media.file_path)
            if media.thumbnail_path and os.path.exists(media.thumbnail_path):
                os.remove(media.thumbnail_path)
            del self._media_library[media_id]
        else:
            media.status = MediaStatus.DELETED
        logger.info("media_deleted", media_id=media_id, permanent=permanent)
        return True

    def get_mission_folders(self) -> list[MediaMissionFolder]:
        folders_map: dict[str, list[MediaInfo]] = {}
        for media in self._media_library.values():
            mid = media.metadata.mission_id or "unknown"
            if mid not in folders_map:
                folders_map[mid] = []
            folders_map[mid].append(media)
        result = []
        for mission_id, media_list in folders_map.items():
            total_size = sum(m.file_size_bytes for m in media_list)
            timestamps = [m.metadata.timestamp for m in media_list if m.metadata.timestamp]
            thumbnails = [m.thumbnail_path for m in media_list if m.thumbnail_path][:4]
            folders_map[mission_id] = media_list
            result.append(MediaMissionFolder(
                mission_id=mission_id,
                mission_name=f"Mission {mission_id[:8]}",
                media_count=len(media_list),
                total_size_bytes=total_size,
                first_captured_at=min(timestamps) if timestamps else None,
                last_captured_at=max(timestamps) if timestamps else None,
                thumbnail_paths=thumbnails,
            ))
        return result

    def get_media_by_mission(self, mission_id: str) -> list[MediaInfo]:
        return [m for m in self._media_library.values() if m.metadata.mission_id == mission_id]

    def generate_thumbnail(self, media_id: str) -> str | None:
        media = self._media_library.get(media_id)
        if not media:
            return None
        thumb_filename = f"thumb_{media.filename.rsplit('.', 1)[0]}.jpg"
        thumb_dir = os.path.join(camera_settings.media_storage_path, "thumbnails")
        os.makedirs(thumb_dir, exist_ok=True)
        thumb_path = os.path.join(thumb_dir, thumb_filename)
        with open(thumb_path, "w") as f:
            f.write(f"Thumbnail placeholder: {media_id}")
        media.thumbnail_path = thumb_path
        return thumb_path

    def verify_checksum(self, media_id: str) -> bool:
        media = self._media_library.get(media_id)
        if not media or not media.checksum or not os.path.exists(media.file_path):
            return False
        with open(media.file_path, "rb") as f:
            actual_hash = sha256(f.read()).hexdigest()
        return actual_hash == media.checksum

    async def upload_media(self, media_id: str) -> bool:
        """Simulate upload with retry logic."""
        media = self._media_library.get(media_id)
        if not media:
            return False
        media.status = MediaStatus.UPLOADING
        await self._notify("media.upload_progress", {"media_id": media_id, "progress": 0})
        for attempt in range(camera_settings.upload_retry_attempts):
            try:
                await asyncio.sleep(0.5)
                media.status = MediaStatus.UPLOADED
                media.updated_at = datetime.now(UTC).isoformat()
                await self._notify("media.upload_progress", {"media_id": media_id, "progress": 100})
                logger.info("media_uploaded", media_id=media_id, attempt=attempt + 1)
                return True
            except Exception as e:
                logger.warning("upload_attempt_failed", media_id=media_id, attempt=attempt + 1, error=str(e))
                if attempt < camera_settings.upload_retry_attempts - 1:
                    await asyncio.sleep(camera_settings.upload_retry_delay_s * (attempt + 1))
        media.status = MediaStatus.FAILED
        logger.error("upload_failed", media_id=media_id)
        return False

    async def download_media(self, media_id: str) -> tuple[bytes | None, str | None]:
        media = self._media_library.get(media_id)
        if not media or not os.path.exists(media.file_path):
            return None, None
        with open(media.file_path, "rb") as f:
            data = f.read()
        return data, media.filename

    def get_storage_usage(self) -> StorageUsage:
        svc = get_camera_service()
        return svc.get_storage_usage()

    def update_metadata(self, media_id: str, metadata: dict[str, Any]) -> MediaInfo | None:
        media = self._media_library.get(media_id)
        if not media:
            return None
        for key, value in metadata.items():
            if hasattr(media.metadata, key):
                setattr(media.metadata, key, value)
            elif key == "tags":
                media.tags = value
        media.updated_at = datetime.now(UTC).isoformat()
        return media

    def on_event(self, callback):
        self._listeners.append(callback)

    async def _notify(self, event_type: str, data: Any):
        for cb in self._listeners:
            try:
                await cb(event_type, data)
            except Exception:
                pass

    async def _retention_loop(self):
        while True:
            try:
                await asyncio.sleep(3600)
                self._apply_retention()
            except asyncio.CancelledError:
                break
            except Exception:
                logger.exception("retention_loop_error")

    def _apply_retention(self):
        now = datetime.now(UTC)
        cutoff_photos = now - timedelta(days=camera_settings.retention_days_photos)
        cutoff_videos = now - timedelta(days=camera_settings.retention_days_videos)
        to_delete = []
        for mid, media in self._media_library.items():
            captured = datetime.fromisoformat(media.metadata.timestamp) if media.metadata.timestamp else now
            cutoff = cutoff_videos if media.media_type == MediaType.VIDEO else cutoff_photos
            if captured < cutoff:
                to_delete.append(mid)
        for mid in to_delete:
            self.delete_media(mid, permanent=True)
        if to_delete:
            logger.info("retention_applied", deleted_count=len(to_delete))


_media_service: MediaService | None = None


def get_media_service() -> MediaService:
    global _media_service
    if _media_service is None:
        _media_service = MediaService()
    return _media_service
