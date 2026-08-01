"""Confidence filtering, risk scoring, and defect summarization."""

from app.vision.config import get_vision_settings
from app.vision.models.enums import (
    COMPONENT_CRITICALITY,
    SEVERITY_RISK_WEIGHTS,
    SeverityLevel,
)
from app.vision.models.schemas import DefectSummary, DetectionResult


def confidence_filter(
    detections: list[DetectionResult],
    reportable_threshold: float | None = None,
    low_threshold: float | None = None,
) -> tuple[list[DetectionResult], list[DetectionResult]]:
    """Split detections into reportable and low-confidence groups.

    Args:
        detections: All detections from inference.
        reportable_threshold: Minimum confidence for reportable findings.
        low_threshold: Minimum confidence for low-confidence findings.

    Returns:
        Tuple of (reportable_detections, low_confidence_detections).
    """
    settings = get_vision_settings()
    rep_thresh = reportable_threshold or settings.confidence_threshold_reportable
    low_thresh = low_threshold or settings.confidence_threshold_low

    reportable: list[DetectionResult] = []
    low_conf: list[DetectionResult] = []

    for d in detections:
        if d.confidence_score >= rep_thresh:
            reportable.append(d)
            d.requires_manual_review = False
        elif d.confidence_score >= low_thresh:
            d.requires_manual_review = True
            reportable.append(d)
        else:
            low_conf.append(d)

    return reportable, low_conf


def filter_by_confidence(
    detections: list[DetectionResult],
    min_confidence: float = 0.0,
    max_confidence: float = 1.0,
) -> list[DetectionResult]:
    """Filter detections to a confidence range."""
    return [d for d in detections if min_confidence <= d.confidence_score <= max_confidence]


def compute_risk_score(
    detections: list[DetectionResult],
    severity_weight: float | None = None,
    confidence_weight: float | None = None,
    component_weight: float | None = None,
) -> float:
    """Compute a weighted overall risk score from a set of detections.

    Formula:
        risk = Σ(severity_weight * sev_score + conf_weight * conf + comp_weight * comp_crit)
        normalized to [0, 1].

    Returns:
        Float between 0.0 (no risk) and 1.0 (critical risk).
    """
    if not detections:
        return 0.0

    settings = get_vision_settings()
    weights = settings.risk_weights
    sw = severity_weight if severity_weight is not None else weights.get("severity", 0.5)
    cw = confidence_weight if confidence_weight is not None else weights.get("confidence", 0.3)
    cmp_w = component_weight if component_weight is not None else weights.get("component_criticality", 0.2)

    total_score = 0.0
    for d in detections:
        sev_score = SEVERITY_RISK_WEIGHTS.get(d.severity.value, 0.0)
        comp_crit = COMPONENT_CRITICALITY.get(d.component_category.value, 0.1)
        score = sw * sev_score + cw * d.confidence_score + cmp_w * comp_crit
        total_score += score

    n = len(detections)
    return min(total_score / n, 1.0) if n > 0 else 0.0


def compute_defect_summary(
    detections: list[DetectionResult],
    risk_score: float | None = None,
) -> DefectSummary:
    """Aggregate detections into a structured DefectSummary."""
    summary = DefectSummary()
    summary.total_defects = len(detections)

    if not detections:
        return summary

    confidences = []
    for d in detections:
        summary.by_severity[d.severity.value] = summary.by_severity.get(d.severity.value, 0) + 1
        summary.by_type[d.defect_type.value] = summary.by_type.get(d.defect_type.value, 0) + 1
        summary.by_component[d.component_category.value] = summary.by_component.get(d.component_category.value, 0) + 1
        confidences.append(d.confidence_score)

        if d.severity == SeverityLevel.critical:
            summary.critical_count += 1
        elif d.severity == SeverityLevel.high:
            summary.high_count += 1
        elif d.severity == SeverityLevel.medium:
            summary.medium_count += 1
        elif d.severity == SeverityLevel.low:
            summary.low_count += 1

        if d.requires_manual_review:
            summary.requires_manual_review += 1

    summary.average_confidence = sum(confidences) / len(confidences) if confidences else 0.0
    summary.overall_risk_score = risk_score if risk_score is not None else compute_risk_score(detections)

    return summary
