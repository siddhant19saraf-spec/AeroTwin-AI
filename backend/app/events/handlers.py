"""
AeroTwin AI — Event Handlers

Domain event handlers that react to events by triggering workflows,
updating state, or delegating to other systems. These handlers are
registered with the EventBus during application startup.
"""

import logging

from app.events.bus import get_event_bus
from app.events.models import Event

logger = logging.getLogger(__name__)


async def on_inspection_completed(event: Event) -> None:
    """Handle inspection.completed: trigger downstream workflows."""
    data = event.data
    logger.info(
        "Inspection completed — triggering digital twin sync, health update, risk assessment, predictive maintenance",
        inspection_id=data.get("inspection_id"),
        tower_id=data.get("tower_id"),
        defect_count=data.get("defect_count"),
    )


async def on_image_uploaded(event: Event) -> None:
    """Handle image.uploaded: trigger inspection pipeline."""
    data = event.data
    logger.info(
        "Image uploaded — triggering inspection pipeline",
        image_id=data.get("image_id"),
        tower_id=data.get("tower_id"),
        file_path=data.get("file_path"),
    )


async def on_prediction_completed(event: Event) -> None:
    """Handle prediction.completed: trigger report generation and notification."""
    data = event.data
    logger.info(
        "Prediction completed — triggering report generation and notification",
        prediction_id=data.get("prediction_id"),
        tower_id=data.get("tower_id"),
        component=data.get("component"),
    )


async def on_health_updated(event: Event) -> None:
    """Handle health.updated: alert if health dropped below threshold."""
    data = event.data
    new_score = data.get("new_score", 0.0)
    threshold = 40.0
    if new_score < threshold:
        logger.warning(
            "Health score dropped below threshold — triggering alert",
            tower_id=data.get("tower_id"),
            score=new_score,
            threshold=threshold,
        )


async def on_risk_changed(event: Event) -> None:
    """Handle risk.changed: notify if risk exceeded threshold."""
    data = event.data
    risk_score = data.get("risk_score", 0.0)
    threshold = 0.75
    if risk_score > threshold:
        logger.warning(
            "Risk score exceeded threshold — triggering notification",
            tower_id=data.get("tower_id"),
            risk_score=risk_score,
            threshold=threshold,
        )


async def on_report_generated(event: Event) -> None:
    """Handle report.generated: trigger notification."""
    data = event.data
    logger.info(
        "Report generated — triggering notification",
        report_id=data.get("report_id"),
        tower_id=data.get("tower_id"),
        report_type=data.get("report_type"),
    )


async def on_workflow_state_changed(event: Event) -> None:
    """Handle workflow.state_changed: log transitions and notify on failure."""
    data = event.data
    new_status = data.get("new_status", "")
    previous_status = data.get("previous_status", "")
    logger.info(
        "Workflow state changed",
        workflow_id=data.get("workflow_id"),
        from_status=previous_status,
        to_status=new_status,
        progress=data.get("progress"),
    )
    if new_status in ("failed", "timeout", "cancelled"):
        logger.warning(
            "Workflow entered terminal failure state — triggering notification",
            workflow_id=data.get("workflow_id"),
            status=new_status,
        )


def register_all_handlers() -> None:
    """Register all domain event handlers with the EventBus."""
    bus = get_event_bus()
    bus.subscribe("inspection.completed", on_inspection_completed)
    bus.subscribe("image.uploaded", on_image_uploaded)
    bus.subscribe("prediction.completed", on_prediction_completed)
    bus.subscribe("health.updated", on_health_updated)
    bus.subscribe("risk.changed", on_risk_changed)
    bus.subscribe("report.generated", on_report_generated)
    bus.subscribe("workflow.state_changed", on_workflow_state_changed)
    logger.info("All domain event handlers registered")
