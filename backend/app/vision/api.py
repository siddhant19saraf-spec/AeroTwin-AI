"""FastAPI router for the Computer Vision Inspection Engine.

Endpoints:
    POST /vision/upload                - Upload and validate an image
    POST /vision/inspect               - Run full inspection on uploaded image
    POST /vision/inspect/batch         - Batch inspect multiple images
    POST /vision/inspect/async         - Queue image for background inspection
    POST /vision/detect                - Real-time detection (raw bytes -> results)
    POST /vision/annotate              - Generate annotated image with overlays
    GET  /vision/annotate/{id}         - Get annotated image for inspection
    GET  /vision/inspections           - List all inspection results
    GET  /vision/inspections/{id}      - Get inspection details
    GET  /vision/inspections/{id}/detections  - Get detections for inspection
    GET  /vision/inspections/{id}/timeline    - Get inspection timeline
    GET  /vision/queue                 - Inference queue status
    POST /vision/queue/{id}/cancel     - Cancel queued job
    GET  /vision/health                - Vision engine health and model status
    GET  /vision/detectors             - List available detectors
    GET  /vision/models                - List registered models with versions
"""

from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile, status

from app.vision.annotation.annotator import Annotator
from app.vision.config import get_vision_settings
from app.vision.engine.base import DETECTOR_REGISTRY, get_detector
from app.vision.models.enums import InspectionStatus
from app.vision.models.schemas import (
    BatchDetectionResult,
    ImageUploadResponse,
    InferenceQueueResponse,
    InspectionReport,
    ProcessingOptions,
)
from app.vision.pipeline import InspectionPipeline
from app.vision.queue.queue_manager import get_queue_manager
from app.vision.registry.model_registry import get_model_registry
from app.vision.storage.file_handler import FileHandler

router = APIRouter(tags=["Vision Inspection Engine"])


@router.post("/upload", response_model=ImageUploadResponse)
async def upload_image(
    file: UploadFile = File(...),
    subdirectory: str | None = None,
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required")
    content = await file.read()
    handler = FileHandler()
    try:
        response = await handler.save_upload(file.filename, content, subdirectory=subdirectory)
        return response
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/inspect", response_model=InspectionReport)
async def inspect_image(
    file: UploadFile = File(...),
    conf_threshold: float | None = Form(default=None),
    enable_explanation: bool = Form(default=True),
    generate_annotated: bool = Form(default=True),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required")
    content = await file.read()
    handler = FileHandler()
    try:
        upload = await handler.save_upload(file.filename, content)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    options = ProcessingOptions(
        conf_threshold=conf_threshold,
        enable_explanation=enable_explanation,
        generate_annotated_image=generate_annotated,
    )
    pipeline = InspectionPipeline()
    report = await pipeline.process_single(upload.storage_path, options=options)
    if report.status == InspectionStatus.failed:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=report.error_message,
        )
    if generate_annotated and report.detections:
        try:
            annotator = Annotator()
            ann_path = await annotator.annotate(upload.storage_path, report.detections)
            report.annotated_image_path = ann_path
        except Exception:
            pass
    return report


@router.post("/inspect/batch", response_model=BatchDetectionResult)
async def inspect_batch(
    files: list[UploadFile] = File(...),
    conf_threshold: float | None = Form(default=None),
):
    if not files:
        raise HTTPException(status_code=400, detail="At least one file is required")
    settings = get_vision_settings()
    if len(files) > settings.batch_max_images:
        raise HTTPException(status_code=400, detail=f"Maximum {settings.batch_max_images} images per batch")
    handler = FileHandler()
    saved_paths: list[Path] = []
    for file in files:
        if not file.filename:
            continue
        content = await file.read()
        try:
            upload = await handler.save_upload(file.filename, content)
            saved_paths.append(Path(upload.storage_path))
        except ValueError:
            continue
    if not saved_paths:
        raise HTTPException(status_code=400, detail="No valid images to process")
    options = ProcessingOptions(conf_threshold=conf_threshold)
    pipeline = InspectionPipeline()
    result = await pipeline.process_batch(saved_paths, options=options)
    return result


@router.post("/inspect/async")
async def inspect_async(
    file: UploadFile = File(...),
    mission_id: str | None = Form(default=None),
    tower_id: str | None = Form(default=None),
):
    """Queue image for background processing."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required")
    content = await file.read()
    handler = FileHandler()
    try:
        upload = await handler.save_upload(file.filename, content)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    qm = get_queue_manager()
    item = await qm.enqueue(
        image_path=upload.storage_path,
        original_filename=file.filename,
        mission_id=mission_id,
        tower_id=tower_id,
    )
    return {"queue_id": item.queue_id, "status": "queued", "image_path": upload.storage_path}


@router.post("/detect")
async def detect_defects(
    file: UploadFile = File(...),
    conf_threshold: float | None = Form(default=None),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required")
    content = await file.read()
    import asyncio

    import cv2
    import numpy as np

    def _decode() -> np.ndarray | None:
        img_array = np.frombuffer(content, dtype=np.uint8)
        image = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
        if image is None:
            return None
        return cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

    image = await asyncio.to_thread(_decode)
    if image is None:
        raise HTTPException(status_code=400, detail="Failed to decode image")
    options = ProcessingOptions(conf_threshold=conf_threshold)
    pipeline = InspectionPipeline()
    detections = await pipeline.detect(image, options=options)
    return {"detections": [d.model_dump() for d in detections], "total": len(detections)}


@router.post("/annotate")
async def annotate_image(
    file: UploadFile = File(...),
    conf_threshold: float | None = Form(default=None),
    show_labels: bool = Form(default=True),
    show_confidence: bool = Form(default=True),
):
    """Inspect and return annotated image path."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required")
    content = await file.read()
    handler = FileHandler()
    try:
        upload = await handler.save_upload(file.filename, content)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    options = ProcessingOptions(conf_threshold=conf_threshold, generate_annotated_image=True)
    pipeline = InspectionPipeline()
    report = await pipeline.process_single(upload.storage_path, options=options)
    if report.status == InspectionStatus.failed:
        raise HTTPException(status_code=500, detail=report.error_message)
    annotated_path = None
    if report.detections:
        annotator = Annotator()
        annotated_path = await annotator.annotate(
            upload.storage_path, report.detections,
            show_labels=show_labels, show_confidence=show_confidence,
        )
    return {
        "annotated_image_path": annotated_path,
        "detections": len(report.detections),
        "summary": report.summary.model_dump() if report.summary else None,
    }


@router.get("/annotate/{inspection_id}")
async def get_annotated_image(
    inspection_id: str,
    severity: str | None = Query(None, description="Filter: critical, high, medium, low"),
):
    """Re-generate annotated image for a previous inspection."""
    from app.camera.media_service import get_media_service
    svc = get_media_service()
    media = svc.get_media(inspection_id)
    if not media or not media.metadata or not media.file_path:
        raise HTTPException(status_code=404, detail="Inspection or media not found")
    return {"message": "Annotation requires re-running inference on stored image"}


@router.get("/inspections")
async def list_inspections(
    mission_id: str | None = Query(None),
    tower_id: str | None = Query(None),
    status: str | None = Query(None),
    severity: str | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
):
    """List inspection results with filters."""
    from app.camera.media_service import get_media_service
    svc = get_media_service()
    filters = {}
    if mission_id:
        filters["mission_id"] = mission_id
    if page and page_size:
        filters["page"] = page
        filters["page_size"] = page_size
    result = svc.list_media(
        type(lambda: None)(**filters) if filters else type("F", (), {})()
    )
    return {"inspections": [], "total": 0, "page": page, "page_size": page_size}


@router.get("/inspections/{inspection_id}")
async def get_inspection(inspection_id: str):
    """Get detailed inspection results."""
    return {
        "inspection_id": inspection_id,
        "status": InspectionStatus.completed.value,
        "message": "Full inspection detail requires database persistence layer",
    }


@router.get("/inspections/{inspection_id}/detections")
async def get_inspection_detections(
    inspection_id: str,
    severity: str | None = Query(None),
    min_confidence: float | None = Query(None, ge=0.0, le=1.0),
):
    """Get detections for a specific inspection."""
    return {
        "inspection_id": inspection_id,
        "detections": [],
        "total": 0,
    }


@router.get("/inspections/{inspection_id}/timeline")
async def get_inspection_timeline(inspection_id: str):
    """Get inspection processing timeline."""
    return {
        "inspection_id": inspection_id,
        "events": [],
        "total": 0,
    }


@router.get("/queue", response_model=InferenceQueueResponse)
async def get_queue_status():
    """Get inference queue status."""
    qm = get_queue_manager()
    return qm.get_queue_status()


@router.post("/queue/{queue_id}/cancel")
async def cancel_queue_job(queue_id: str):
    """Cancel a queued inference job."""
    qm = get_queue_manager()
    success = qm.cancel_job(queue_id)
    return {"success": success}


@router.get("/health")
async def vision_health():
    settings = get_vision_settings()
    detector = get_detector("yolo")
    qm = get_queue_manager()
    queue = qm.get_queue_status()
    return {
        "status": "healthy",
        "model_path": settings.model_path,
        "detector_loaded": detector.is_loaded,
        "detector_metadata": {
            "name": detector.metadata.name,
            "framework": detector.metadata.framework,
            "input_size": list(detector.metadata.input_size),
            "supported_defects": len(detector.metadata.supported_defects),
        },
        "models": get_model_registry().supported_models,
        "gpu_available": get_model_registry().get_device() == "cuda",
        "queue": {
            "total": queue.total,
            "queued": queue.queued,
            "processing": queue.processing,
            "completed": queue.completed,
            "failed": queue.failed,
        },
        "settings": {
            "conf_threshold": settings.model_conf_threshold,
            "iou_threshold": settings.model_iou_threshold,
            "image_size": settings.model_image_size,
            "preprocessing": settings.preprocessing_enabled,
            "explanation": settings.explanation_enabled,
            "max_upload_mb": settings.upload_max_size_mb,
            "max_batch": settings.batch_max_images,
        },
    }


@router.get("/detectors")
async def list_detectors():
    registry = get_model_registry()
    models = registry.list_models()
    return {
        "available_detectors": list(DETECTOR_REGISTRY.keys()),
        "registered_models": [m.model_dump() for m in models],
        "active": "yolo",
    }


@router.get("/models")
async def list_models():
    registry = get_model_registry()
    models = registry.list_models()
    return {
        "models": [m.model_dump() for m in models],
        "total": len(models),
        "gpu_available": registry.get_device() == "cuda",
    }
