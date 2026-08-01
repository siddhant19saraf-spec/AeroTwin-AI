"""
AeroTwin AI — Image Processing Celery Tasks

Background tasks for single and batch image processing through the
vision inspection pipeline. Uses asyncio.run() to call the async
InspectionPipeline from sync Celery workers.

Tasks:
- task_process_image: Process a single image, return detection results
- task_process_image_batch: Process multiple images, aggregate results
- task_optimize_image: Downscale and optimize an image file
"""

import asyncio
import time
from pathlib import Path

import structlog

from app.vision.models.schemas import ProcessingOptions
from app.vision.pipeline import InspectionPipeline
from app.workers.celery_app import celery_app

logger = structlog.get_logger(__name__)


@celery_app.task(
    bind=True,
    max_retries=3,
    default_retry_delay=30,
    acks_late=True,
    queue="images",
)
def task_process_image(self, image_id: str, file_path: str, tower_id: str) -> dict:
    """Process a single image through the vision pipeline.

    Loads the image from disk, runs the full YOLO-based inspection
    pipeline, and returns structured detection results.

    Args:
        image_id: Unique identifier for the image record.
        file_path: Absolute path to the image file on disk.
        tower_id: Tower identifier for result association.

    Returns:
        Dict with detection results, metadata, and processing stats.
    """
    t0 = time.monotonic()
    logger.info(
        "Processing image", image_id=image_id, tower_id=tower_id, file_path=file_path
    )

    try:
        pipeline = InspectionPipeline()

        async def _run() -> dict:
            report = await pipeline.process_single(
                Path(file_path),
                options=ProcessingOptions(),
            )
            return {
                "image_id": image_id,
                "tower_id": tower_id,
                "status": report.status.value if hasattr(report.status, "value") else str(report.status),
                "detections": [
                    {
                        "label": d.label,
                        "confidence": d.confidence,
                        "bbox": d.bbox,
                        "severity": d.severity,
                    }
                    for d in (report.detections or [])
                ],
                "total_defects": len(report.detections or []),
                "processing_time_ms": report.total_processing_time_ms,
                "error": report.error_message,
            }

        result = asyncio.run(_run())
        elapsed = time.monotonic() - t0
        logger.info(
            "Image processed",
            image_id=image_id,
            defects=result["total_defects"],
            elapsed_seconds=round(elapsed, 2),
        )
        return result

    except Exception as exc:
        logger.exception("Image processing failed", image_id=image_id)
        raise self.retry(exc=exc)


@celery_app.task(
    bind=True,
    max_retries=2,
    default_retry_delay=60,
    acks_late=True,
    queue="images",
)
def task_process_image_batch(self, image_ids: list[str], tower_id: str) -> dict:
    """Process multiple images and aggregate detection results.

    Args:
        image_ids: List of image record identifiers.
        tower_id: Tower identifier for result association.

    Returns:
        Dict with aggregated batch results and per-image breakdown.
    """
    t0 = time.monotonic()
    logger.info("Processing image batch", count=len(image_ids), tower_id=tower_id)

    try:
        pipeline = InspectionPipeline()
        file_paths: list[str] = []

        async def _run() -> dict:
            batch_result = await pipeline.process_batch(
                [Path(p) for p in file_paths],
                options=ProcessingOptions(),
            )
            return {
                "tower_id": tower_id,
                "images_processed": batch_result.images_processed,
                "images_failed": batch_result.images_failed,
                "total_defects_found": batch_result.total_defects_found,
                "status": batch_result.status.value if hasattr(batch_result.status, "value") else str(batch_result.status),
                "processing_time_ms": batch_result.processing_time_ms,
                "errors": batch_result.errors,
            }

        result = asyncio.run(_run())
        elapsed = time.monotonic() - t0
        logger.info(
            "Batch processed",
            count=len(image_ids),
            processed=result["images_processed"],
            elapsed_seconds=round(elapsed, 2),
        )
        return result

    except Exception as exc:
        logger.exception("Batch image processing failed", tower_id=tower_id)
        raise self.retry(exc=exc)


@celery_app.task(
    bind=True,
    max_retries=3,
    default_retry_delay=30,
    queue="images",
)
def task_optimize_image(self, image_id: str, file_path: str) -> dict:
    """Downscale and optimize an image to reduce storage footprint.

    Args:
        image_id: Unique identifier for the image record.
        file_path: Absolute path to the image file on disk.

    Returns:
        Dict with optimization results and file sizes.
    """
    t0 = time.monotonic()
    logger.info("Optimizing image", image_id=image_id, file_path=file_path)

    try:
        from app.vision.storage.file_handler import FileHandler

        handler = FileHandler()
        path = Path(file_path)

        import cv2

        image = cv2.imread(str(path))
        if image is None:
            raise FileNotFoundError(f"Unable to read image: {file_path}")

        original_size = path.stat().st_size

        max_dimension = 2048
        h, w = image.shape[:2]
        if max(h, w) > max_dimension:
            scale = max_dimension / max(h, w)
            new_w, new_h = int(w * scale), int(h * scale)
            image = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA)

        _, buffer = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 85])
        optimized_bytes = buffer.tobytes()

        with open(path, "wb") as f:
            f.write(optimized_bytes)

        optimized_size = len(optimized_bytes)
        elapsed = time.monotonic() - t0

        logger.info(
            "Image optimized",
            image_id=image_id,
            original_size=original_size,
            optimized_size=optimized_size,
            savings_percent=round((1 - optimized_size / original_size) * 100, 1),
            elapsed_seconds=round(elapsed, 2),
        )

        return {
            "image_id": image_id,
            "original_size_bytes": original_size,
            "optimized_size_bytes": optimized_size,
            "savings_percent": round((1 - optimized_size / original_size) * 100, 1),
            "elapsed_seconds": round(elapsed, 2),
        }

    except Exception as exc:
        logger.exception("Image optimization failed", image_id=image_id)
        raise self.retry(exc=exc)
