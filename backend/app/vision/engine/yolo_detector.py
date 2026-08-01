"""YOLO-based defect detector using Ultralytics.

YOLOv8 was chosen because:
- Best accuracy/speed trade-off for edge and server deployment
- Mature ecosystem with ONNX/TensorRT export
- Native class mapping and NMS built in
- Simple swap to YOLOv9/v10/v11 by changing model_path

Supports all 12 defect types defined in DefectType enum."""

import asyncio
import threading

import numpy as np
from ultralytics import YOLO

from app.vision.config import get_vision_settings
from app.vision.engine.base import BaseDetector, DetectorMetadata, register_detector
from app.vision.models.enums import (
    DEFECT_TO_COMPONENT,
    DEFECT_TO_DEFAULT_SEVERITY,
    ComponentCategory,
    DefectType,
    SeverityLevel,
)
from app.vision.models.schemas import BoundingBox, DetectionResult, ProcessingOptions

YOLO_DEFECT_CLASSES: dict[int, str] = {
    0: "rust",
    1: "corrosion",
    2: "broken_insulator",
    3: "missing_bolt",
    4: "loose_component",
    5: "bent_structure",
    6: "crack",
    7: "cable_damage",
    8: "vegetation_encroachment",
    9: "bird_nest",
    10: "water_leakage",
    11: "paint_deterioration",
}


@register_detector("yolo")
@register_detector("yolov8")
class YOLODetector(BaseDetector):
    """YOLO-based detector for telecom tower structural defects.

    To swap to a different model version (YOLOv9/v10/v11):
        settings.model_path = "yolov9c.pt"  # or "yolo11n.pt"

    To swap to a completely different framework, subclass BaseDetector
    and register with @register_detector("custom").
    """

    def __init__(self) -> None:
        super().__init__()
        self._settings = get_vision_settings()
        self._class_map: dict[int, str] = YOLO_DEFECT_CLASSES.copy()
        self._model_path: str = self._settings.model_path
        self._infer_lock = threading.Lock()

    async def load_model(self) -> None:
        self._model = await asyncio.to_thread(YOLO, self._model_path)
        self._loaded = True

    async def detect(
        self,
        image: np.ndarray,
        options: ProcessingOptions | None = None,
    ) -> list[DetectionResult]:
        await self.ensure_loaded()

        opts = options or ProcessingOptions()
        conf = opts.conf_threshold or self._settings.model_conf_threshold
        iou = opts.iou_threshold or self._settings.model_iou_threshold
        imgsz = opts.image_size or self._settings.model_image_size

        results = await asyncio.to_thread(
            self._infer_sync,
            image,
            conf,
            iou,
            imgsz,
            opts.max_detections_per_image,
        )

        detections: list[DetectionResult] = []
        if not results or len(results) == 0:
            return detections

        result = results[0]
        h_img, w_img = image.shape[:2]

        if result.boxes is None:
            return detections

        for box in result.boxes:
            class_id = int(box.cls.item())
            confidence = float(box.conf.item())

            defect_name = self._class_map.get(class_id, "unknown")

            try:
                defect_type = DefectType(defect_name)
            except ValueError:
                continue

            component_name = DEFECT_TO_COMPONENT.get(defect_name, "other")
            component = ComponentCategory(component_name)

            severity_name = DEFECT_TO_DEFAULT_SEVERITY.get(defect_name, "low")
            severity = SeverityLevel(severity_name)

            xyxy = box.xyxy[0].tolist()
            x_min, y_min, x_max, y_max = xyxy
            bbox = BoundingBox(
                x_min=x_min,
                y_min=y_min,
                x_max=x_max,
                y_max=y_max,
                width=x_max - x_min,
                height=y_max - y_min,
            )

            requires_manual = confidence < self._settings.confidence_threshold_reportable

            detection = DetectionResult(
                defect_type=defect_type,
                component_category=component,
                severity=severity,
                confidence_score=confidence,
                bbox=bbox,
                image_width=w_img,
                image_height=h_img,
                requires_manual_review=requires_manual,
            )
            detections.append(detection)

        return detections

    def _infer_sync(
        self,
        image: np.ndarray,
        conf: float,
        iou: float,
        imgsz: int,
        max_det: int,
    ):
        with self._infer_lock:
            return self._model(
                image,
                conf=conf,
                iou=iou,
                imgsz=imgsz,
                max_det=max_det,
                half=self._settings.model_half_precision,
                device=self._settings.model_device,
                verbose=False,
            )

    @property
    def metadata(self) -> DetectorMetadata:
        return DetectorMetadata(
            name="yolov8",
            version="8.x",
            framework="ultralytics",
            input_size=(self._settings.model_image_size, self._settings.model_image_size),
            supported_defects=list(DefectType.__members__.keys()),
        )
