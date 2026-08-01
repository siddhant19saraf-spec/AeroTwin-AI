"""Detection engine — abstract base and YOLO implementation."""

from app.vision.engine.base import BaseDetector
from app.vision.engine.yolo_detector import YOLODetector

__all__ = ["BaseDetector", "YOLODetector"]
