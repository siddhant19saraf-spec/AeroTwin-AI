"""Image analysis tools for vision inspection agent — powered by CV engine."""

from pathlib import Path

from app.vision.pipeline import InspectionPipeline

_pipeline: InspectionPipeline | None = None


def _get_pipeline() -> InspectionPipeline:
    global _pipeline
    if _pipeline is None:
        _pipeline = InspectionPipeline()
    return _pipeline


def analyze_tower_image(image_gcs_path: str, tower_id: str) -> dict:
    """Analyze a single tower inspection image for structural defects.

    Uses the YOLO-based computer vision engine to detect rust, corrosion,
    cracks, broken insulators, missing bolts, and other telecom tower defects.

    Args:
        image_gcs_path: Path to the image to analyze (local or GCS).
        tower_id: UUID string of the tower being inspected.

    Returns:
        dict with detected defects, confidence scores, and bounding boxes
        compatible with the ADK vision_inspector agent.
    """
    import asyncio

    path = Path(image_gcs_path)
    if not path.exists():
        return _mock_analysis(image_gcs_path)

    try:
        pipeline = _get_pipeline()
        report = asyncio.run(pipeline.process_single(path))

        defects = []
        for detection in report.detections:
            defects.append({
                "component": detection.component_category.value,
                "defect_type": detection.defect_type.value,
                "severity": detection.severity.value,
                "confidence_score": round(detection.confidence_score, 4),
                "description": f"{detection.defect_type.value} detected on {detection.component_category.value} "
                               f"with {detection.confidence_score:.1%} confidence.",
                "bbox_coords": {
                    "x": round(detection.bbox.x_min, 2),
                    "y": round(detection.bbox.y_min, 2),
                    "width": round(detection.bbox.width, 2),
                    "height": round(detection.bbox.height, 2),
                },
                "recommendation": detection.recommendation or "Manual review recommended.",
                "risk_score": round(detection.risk_score, 4) if detection.risk_score else None,
            })

        return {
            "status": "success" if report.status.value == "completed" else "partial",
            "image_path": image_gcs_path,
            "defects_found": defects,
            "total_defects": len(defects),
            "analysis_time_ms": round(report.total_processing_time_ms or 0, 2),
            "overall_risk_score": round(report.summary.overall_risk_score, 4) if report.summary else None,
        }

    except Exception as exc:
        return _mock_analysis(image_gcs_path, error=str(exc))


def _mock_analysis(image_gcs_path: str, error: str | None = None) -> dict:
    """Fallback mock analysis when CV engine is unavailable or image not found.

    Returns simulated defects to maintain agent pipeline functionality
    during development or when model files are not deployed.
    """
    return {
        "status": "fallback",
        "image_path": image_gcs_path,
        "fallback_reason": error or "Image not found — using simulated detection",
        "defects_found": [
            {
                "component": "antenna_mount",
                "defect_type": "corrosion",
                "severity": "medium",
                "confidence_score": 0.87,
                "description": "Surface corrosion detected on the antenna mounting bracket.",
                "bbox_coords": {"x": 120, "y": 340, "width": 45, "height": 30},
                "recommendation": "Schedule cleaning and protective coating within 30 days.",
            },
        ],
        "total_defects": 1,
        "analysis_time_ms": 3200,
    }
