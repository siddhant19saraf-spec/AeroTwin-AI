"""Google ADK Vision Agent — allows agents to request inference and receive results."""

import structlog

logger = structlog.get_logger(__name__)


class VisionAgentTool:
    """ADK-compatible tools for the Vision Inspection Engine.

    Agents can call these tools to:
    - Request inference on an image
    - Receive detection results
    - Trigger maintenance recommendations
    - Update Digital Twin with findings
    """

    @staticmethod
    async def inspect_image(image_path: str, conf_threshold: float = 0.25) -> dict:
        """Run AI inspection on an image path. Returns detections and summary."""
        from app.vision.models.schemas import ProcessingOptions
        from app.vision.pipeline import InspectionPipeline
        pipeline = InspectionPipeline()
        options = ProcessingOptions(conf_threshold=conf_threshold)
        report = await pipeline.process_single(image_path, options=options)
        return {
            "status": report.status.value,
            "total_defects": len(report.detections),
            "risk_score": report.summary.overall_risk_score if report.summary else 0.0,
            "detections": [d.model_dump() for d in report.detections],
            "summary": report.summary.model_dump() if report.summary else None,
        }

    @staticmethod
    async def get_defect_summary(inspection_id: str) -> dict:
        """Get aggregated defect summary for a completed inspection."""
        from app.vision.queue.queue_manager import get_queue_manager
        qm = get_queue_manager()
        cached = qm.get_cached_result(inspection_id)
        if cached:
            return {
                "found": True,
                "summary": cached.summary.model_dump() if cached.summary else None,
                "detections": [d.model_dump() for d in cached.detections],
            }
        return {"found": False, "message": "Inspection not found in cache"}

    @staticmethod
    async def get_maintenance_recommendations(inspection_id: str) -> list[dict]:
        """Generate maintenance recommendations from inspection results."""
        from app.vision.queue.queue_manager import get_queue_manager
        qm = get_queue_manager()
        cached = qm.get_cached_result(inspection_id)
        if not cached:
            return []
        recommendations = []
        for d in cached.detections:
            if d.severity.value in ("critical", "high"):
                recommendations.append({
                    "defect_type": d.defect_type.value,
                    "severity": d.severity.value,
                    "component": d.component_category.value,
                    "confidence": d.confidence_score,
                    "recommendation": d.recommendation or "Inspect and repair",
                    "priority": d.repair_priority.value,
                })
        return recommendations

    @staticmethod
    async def get_digital_twin_update(inspection_id: str) -> dict:
        """Get structured data for Digital Twin synchronization."""
        from app.vision.queue.queue_manager import get_queue_manager
        qm = get_queue_manager()
        cached = qm.get_cached_result(inspection_id)
        if not cached:
            return {"updated": False}
        critical = [d for d in cached.detections if d.severity.value == "critical"]
        high = [d for d in cached.detections if d.severity.value == "high"]
        return {
            "updated": True,
            "inspection_id": inspection_id,
            "total_defects": len(cached.detections),
            "critical_count": len(critical),
            "high_count": len(high),
            "risk_score": cached.summary.overall_risk_score if cached.summary else 0.0,
            "defects": [
                {
                    "type": d.defect_type.value,
                    "severity": d.severity.value,
                    "component": d.component_category.value,
                    "confidence": d.confidence_score,
                }
                for d in cached.detections
            ],
        }


vision_agent_tools = VisionAgentTool()
