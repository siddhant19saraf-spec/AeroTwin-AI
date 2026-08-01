"""Background inference queue — async job processing with retry and caching."""

import asyncio
from typing import Any

import structlog

from app.vision.models.enums import QueueStatus
from app.vision.models.schemas import (
    InferenceQueueItem,
    InferenceQueueResponse,
    ProcessingOptions,
)
from app.vision.pipeline import InspectionPipeline

logger = structlog.get_logger(__name__)


class QueueManager:
    """Manages background inference jobs with retry and caching."""

    def __init__(self):
        self._queue: list[InferenceQueueItem] = []
        self._processing: set[str] = set()
        self._results_cache: dict[str, Any] = {}
        self._cache_ttl: float = 300.0
        self._worker_task: asyncio.Task | None = None
        self._running = False
        self._pipeline = InspectionPipeline()
        self._listeners: list = []

    async def start(self):
        if self._running:
            return
        self._running = True
        self._worker_task = asyncio.create_task(self._worker_loop())
        logger.info("queue_manager_started")

    async def stop(self):
        self._running = False
        if self._worker_task:
            self._worker_task.cancel()
            try:
                await self._worker_task
            except asyncio.CancelledError:
                pass
        logger.info("queue_manager_stopped")

    async def enqueue(
        self,
        image_path: str,
        original_filename: str,
        mission_id: str | None = None,
        tower_id: str | None = None,
        detector: str = "yolo",
        priority: int = 0,
    ) -> InferenceQueueItem:
        item = InferenceQueueItem(
            image_path=image_path,
            original_filename=original_filename,
            mission_id=mission_id,
            tower_id=tower_id,
            detector=detector,
            status=QueueStatus.queued,
        )
        self._queue.append(item)
        self._queue.sort(key=lambda x: priority, reverse=True)
        await self._notify("queue.enqueued", item.model_dump(mode="json"))
        logger.info("job_enqueued", image=original_filename, detector=detector)
        return item

    async def _worker_loop(self):
        while self._running:
            try:
                pending = [q for q in self._queue if q.status == QueueStatus.queued]
                if not pending:
                    await asyncio.sleep(0.5)
                    continue
                item = pending[0]
                item.status = QueueStatus.processing
                self._processing.add(item.queue_id)
                await self._notify("queue.processing", {"queue_id": item.queue_id})
                try:
                    options = ProcessingOptions(detector=item.detector)
                    report = await self._pipeline.process_single(
                        item.image_path, options=options
                    )
                    item.status = QueueStatus.completed
                    item.inspection_id = str(report.report_id)
                    self._results_cache[item.queue_id] = report
                    await self._notify("queue.completed", {
                        "queue_id": item.queue_id,
                        "inspection_id": item.inspection_id,
                        "defects": len(report.detections),
                    })
                    logger.info("job_completed", queue_id=item.queue_id)
                except Exception as e:
                    item.retry_count += 1
                    item.error_message = str(e)
                    if item.retry_count >= item.max_retries:
                        item.status = QueueStatus.failed
                        await self._notify("queue.failed", {
                            "queue_id": item.queue_id,
                            "error": str(e),
                        })
                        logger.error("job_failed", queue_id=item.queue_id, error=str(e))
                    else:
                        item.status = QueueStatus.queued
                        delay = 2.0 ** item.retry_count
                        await asyncio.sleep(delay)
                        logger.warning("job_retry", queue_id=item.queue_id, attempt=item.retry_count)
                finally:
                    self._processing.discard(item.queue_id)
            except asyncio.CancelledError:
                break
            except Exception:
                logger.exception("queue_worker_error")

    def get_queue_status(self) -> InferenceQueueResponse:
        total = len(self._queue)
        queued = sum(1 for q in self._queue if q.status == QueueStatus.queued)
        processing = sum(1 for q in self._queue if q.status == QueueStatus.processing)
        completed = sum(1 for q in self._queue if q.status == QueueStatus.completed)
        failed = sum(1 for q in self._queue if q.status == QueueStatus.failed)
        return InferenceQueueResponse(
            items=self._queue[-50:],
            total=total,
            queued=queued,
            processing=processing,
            completed=completed,
            failed=failed,
        )

    def get_cached_result(self, queue_id: str) -> Any | None:
        return self._results_cache.get(queue_id)

    def clear_cache(self):
        self._results_cache.clear()
        logger.info("queue_cache_cleared")

    def cancel_job(self, queue_id: str) -> bool:
        for item in self._queue:
            if item.queue_id == queue_id and item.status == QueueStatus.queued:
                item.status = QueueStatus.cancelled
                return True
        return False

    def on_event(self, callback):
        self._listeners.append(callback)

    async def _notify(self, event_type: str, data: Any):
        for cb in self._listeners:
            try:
                await cb(event_type, data)
            except Exception:
                pass


_queue_manager: QueueManager | None = None


def get_queue_manager() -> QueueManager:
    global _queue_manager
    if _queue_manager is None:
        _queue_manager = QueueManager()
    return _queue_manager
