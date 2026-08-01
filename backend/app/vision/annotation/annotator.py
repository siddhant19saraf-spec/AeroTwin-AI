"""Annotation engine — draws bounding boxes, labels, severity colors on inspection images."""

import uuid
from pathlib import Path

import cv2
import numpy as np

from app.vision.config import get_vision_settings
from app.vision.models.enums import SeverityLevel
from app.vision.models.schemas import DetectionResult

SEVERITY_COLORS: dict[str, tuple[int, int, int]] = {
    "critical": (0, 0, 255),
    "high": (0, 165, 255),
    "medium": (0, 255, 255),
    "low": (0, 255, 0),
    "normal": (255, 255, 255),
}

SEVERITY_THICKNESS: dict[str, int] = {
    "critical": 3,
    "high": 2,
    "medium": 2,
    "low": 1,
    "normal": 1,
}


class Annotator:
    """Draws detection overlays on images — bounding boxes, labels, segmentation masks."""

    def __init__(self):
        self._settings = get_vision_settings()

    async def annotate(
        self,
        image_path: str | Path,
        detections: list[DetectionResult],
        severity_filter: str | None = None,
        show_labels: bool = True,
        show_confidence: bool = True,
        show_segmentation: bool = False,
    ) -> str:
        image = cv2.imread(str(image_path))
        if image is None:
            msg = f"Failed to read image: {image_path}"
            raise FileNotFoundError(msg)

        height, width = image.shape[:2]

        for det in detections:
            if severity_filter and det.severity.value != severity_filter:
                continue

            color = SEVERITY_COLORS.get(det.severity.value, (255, 255, 255))
            thickness = SEVERITY_THICKNESS.get(det.severity.value, 1)

            x1 = int(det.bbox.x_min * width)
            y1 = int(det.bbox.y_min * height)
            x2 = int(det.bbox.x_max * width)
            y2 = int(det.bbox.y_max * height)

            cv2.rectangle(image, (x1, y1), (x2, y2), color, thickness)

            if show_segmentation and det.segmentation_mask:
                overlay = image.copy()
                try:
                    mask = np.array(det.segmentation_mask, dtype=np.int32)
                    if mask.ndim == 2:
                        cv2.fillPoly(overlay, [mask], color)
                        alpha = 0.3
                        image = cv2.addWeighted(overlay, alpha, image, 1 - alpha, 0)
                except Exception:
                    pass

            if show_labels:
                label = det.defect_type.value.replace("_", " ").title()
                if show_confidence:
                    label += f" {det.confidence_score:.0%}"
                (text_w, text_h), baseline = cv2.getTextSize(
                    label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1
                )
                label_y = y1 - 5 if y1 - 5 > text_h else y1 + text_h + 5
                cv2.rectangle(
                    image,
                    (x1, label_y - text_h - baseline),
                    (x1 + text_w, label_y + baseline),
                    color,
                    -1,
                )
                cv2.putText(
                    image, label, (x1, label_y),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1, cv2.LINE_AA,
                )

        annotations_dir = Path(self._settings.upload_storage_path) / "annotated"
        annotations_dir.mkdir(parents=True, exist_ok=True)

        stem = Path(str(image_path)).stem
        ann_filename = f"{stem}_annotated_{uuid.uuid4().hex[:8]}.jpg"
        ann_path = str(annotations_dir / ann_filename)
        cv2.imwrite(ann_path, image)

        return ann_path

    async def annotate_batch(
        self,
        image_path: str | Path,
        detections: list[DetectionResult],
    ) -> dict[str, str | None]:
        return {
            "all": await self.annotate(image_path, detections),
            "critical": await self.annotate(
                image_path, detections, severity_filter="critical"
            ) if any(d.severity == SeverityLevel.critical for d in detections) else None,
            "high": await self.annotate(
                image_path, detections, severity_filter="high"
            ) if any(d.severity == SeverityLevel.high for d in detections) else None,
        }
