"""Non-maximum suppression utilities for duplicate detection removal."""

import numpy as np

from app.vision.models.schemas import DetectionResult


def nms_filter(
    detections: list[DetectionResult],
    iou_threshold: float = 0.5,
    confidence_key: str = "confidence_score",
) -> list[DetectionResult]:
    """Class-aware NMS using IoU. Keeps highest-confidence detection per overlap group.

    Args:
        detections: Raw detection list.
        iou_threshold: IoU threshold for suppression.

    Returns:
        Filtered detection list.
    """
    if not detections:
        return []

    filtered: list[DetectionResult] = []
    grouped: dict[str, list[DetectionResult]] = {}

    for d in detections:
        key = d.defect_type.value
        grouped.setdefault(key, []).append(d)

    for group in grouped.values():
        group.sort(key=lambda x: x.confidence_score, reverse=True)
        keep = _nms_class(group, iou_threshold)
        filtered.extend(keep)

    return filtered


def _nms_class(
    detections: list[DetectionResult],
    iou_threshold: float,
) -> list[DetectionResult]:
    if not detections:
        return []

    boxes = []
    for d in detections:
        boxes.append([d.bbox.x_min, d.bbox.y_min, d.bbox.x_max, d.bbox.y_max])
    boxes_arr = np.array(boxes, dtype=np.float32)

    x1 = boxes_arr[:, 0]
    y1 = boxes_arr[:, 1]
    x2 = boxes_arr[:, 2]
    y2 = boxes_arr[:, 3]

    areas = (x2 - x1) * (y2 - y1)
    order = np.argsort([-d.confidence_score for d in detections])

    keep: list[int] = []
    while order.size > 0:
        i = order[0]
        keep.append(i)
        xx1 = np.maximum(x1[i], x1[order[1:]])
        yy1 = np.maximum(y1[i], y1[order[1:]])
        xx2 = np.minimum(x2[i], x2[order[1:]])
        yy2 = np.minimum(y2[i], y2[order[1:]])

        w = np.maximum(0.0, xx2 - xx1)
        h = np.maximum(0.0, yy2 - yy1)
        inter = w * h
        ovr = inter / (areas[i] + areas[order[1:]] - inter)

        inds = np.where(ovr <= iou_threshold)[0]
        order = order[inds + 1]

    return [detections[i] for i in keep]


def nms_weighted(
    detections: list[DetectionResult],
    iou_threshold: float = 0.5,
) -> list[DetectionResult]:
    """Weighted NMS — merges overlapping boxes by confidence-weighted average.

    Produces smoother bounding boxes for overlapping detections.
    """
    if not detections:
        return []

    filtered = nms_filter(detections, iou_threshold)

    for d in filtered:
        overlapping = [
            o for o in detections
            if o.defect_type == d.defect_type
            and _iou(d.bbox, o.bbox) > iou_threshold
        ]

        if len(overlapping) > 1:
            total_conf = sum(o.confidence_score for o in overlapping)
            if total_conf > 0:
                avg_x = sum(o.bbox.x_min * o.confidence_score for o in overlapping) / total_conf
                avg_y = sum(o.bbox.y_min * o.confidence_score for o in overlapping) / total_conf
                avg_x2 = sum(o.bbox.x_max * o.confidence_score for o in overlapping) / total_conf
                avg_y2 = sum(o.bbox.y_max * o.confidence_score for o in overlapping) / total_conf
                d.bbox.x_min = avg_x
                d.bbox.y_min = avg_y
                d.bbox.x_max = avg_x2
                d.bbox.y_max = avg_y2
                d.bbox.width = avg_x2 - avg_x
                d.bbox.height = avg_y2 - avg_y
                d.confidence_score = max(o.confidence_score for o in overlapping)

    return filtered


def _iou(a: "BoundingBox", b: "BoundingBox") -> float:
    from app.vision.models.schemas import BoundingBox as BB
    if not isinstance(a, BB):
        return 0.0
    x_left = max(a.x_min, b.x_min)
    y_top = max(a.y_min, b.y_min)
    x_right = min(a.x_max, b.x_max)
    y_bottom = min(a.y_max, b.y_max)

    if x_right <= x_left or y_bottom <= y_top:
        return 0.0

    inter_area = (x_right - x_left) * (y_bottom - y_top)
    area_a = a.area
    area_b = b.area
    union = area_a + area_b - inter_area
    return inter_area / union if union > 0 else 0.0
