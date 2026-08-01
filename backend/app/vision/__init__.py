"""Computer Vision Inspection Engine — telecom tower defect detection pipeline."""

from app.vision.annotation.annotator import Annotator
from app.vision.api import router as vision_router
from app.vision.config import VisionSettings, get_vision_settings
from app.vision.engine.base import BaseDetector
from app.vision.engine.yolo_detector import YOLODetector
from app.vision.models.schemas import (
    AnnotatedImageResponse,
    BatchDetectionResult,
    DefectSummary,
    DetectionResult,
    ExplanationEntry,
    ImageMetadata,
    InferenceQueueItem,
    InferenceQueueResponse,
    InspectionReport,
    ModelInfo,
    ProcessingOptions,
)
from app.vision.pipeline import InspectionPipeline
from app.vision.queue.queue_manager import get_queue_manager
from app.vision.registry.model_registry import ModelRegistry, get_model_registry

__all__ = [
    "AnnotatedImageResponse",
    "Annotator",
    "BaseDetector",
    "BatchDetectionResult",
    "DefectSummary",
    "DetectionResult",
    "ExplanationEntry",
    "ImageMetadata",
    "InferenceQueueItem",
    "InferenceQueueResponse",
    "InspectionPipeline",
    "InspectionReport",
    "ModelInfo",
    "ModelRegistry",
    "ProcessingOptions",
    "VisionSettings",
    "YOLODetector",
    "get_model_registry",
    "get_queue_manager",
    "get_vision_settings",
    "vision_router",
]
