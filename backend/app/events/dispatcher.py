"""
AeroTwin AI — Event Dispatcher

Provides higher-level event dispatching with correlation ID tracking,
batch dispatching, and deferred event processing. Wraps the EventBus
with convenience methods for domain events.
"""

from typing import Any

from app.events.bus import get_event_bus
from app.events.models import Event, EventCategory


async def dispatch_event(
    event_type: str,
    category: EventCategory,
    source: str,
    data: dict[str, Any] | None = None,
    correlation_id: str | None = None,
    workflow_id: str | None = None,
    tower_id: str | None = None,
    user_id: str | None = None,
    agent: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> Event:
    """Create and publish an event to the event bus.

    Args:
        event_type: Dot-notation event type (e.g. "inspection.completed").
        category: Event category from EventCategory enum.
        source: Name of the component publishing the event.
        data: Domain-specific payload data.
        correlation_id: Correlation ID for tracing.
        workflow_id: Related workflow identifier.
        tower_id: Related tower identifier.
        user_id: Related user identifier.
        agent: Related agent name.
        metadata: Additional metadata.

    Returns:
        The created Event instance.
    """
    event = Event(
        type=event_type,
        category=category,
        source=source,
        data=data or {},
        correlation_id=correlation_id,
        workflow_id=workflow_id,
        tower_id=tower_id,
        user_id=user_id,
        agent=agent,
        metadata=metadata or {},
    )
    bus = get_event_bus()
    await bus.publish(event)
    return event


async def dispatch_inspection_completed(
    inspection_id: str,
    tower_id: str,
    defect_count: int = 0,
    severity: str = "",
    images_processed: int = 0,
    correlation_id: str | None = None,
    **kwargs: Any,
) -> Event:
    """Dispatch an inspection.completed event."""
    return await dispatch_event(
        event_type="inspection.completed",
        category=EventCategory.INSPECTION,
        source="inspections",
        data={
            "inspection_id": inspection_id,
            "tower_id": tower_id,
            "defect_count": defect_count,
            "severity": severity,
            "images_processed": images_processed,
        },
        correlation_id=correlation_id,
        tower_id=tower_id,
        **kwargs,
    )


async def dispatch_image_uploaded(
    image_id: str,
    tower_id: str,
    file_path: str = "",
    file_size_bytes: int = 0,
    content_type: str = "",
    correlation_id: str | None = None,
    **kwargs: Any,
) -> Event:
    """Dispatch an image.uploaded event."""
    return await dispatch_event(
        event_type="image.uploaded",
        category=EventCategory.INSPECTION,
        source="images",
        data={
            "image_id": image_id,
            "tower_id": tower_id,
            "file_path": file_path,
            "file_size_bytes": file_size_bytes,
            "content_type": content_type,
        },
        correlation_id=correlation_id,
        tower_id=tower_id,
        **kwargs,
    )


async def dispatch_prediction_completed(
    prediction_id: str,
    tower_id: str,
    component: str = "",
    rul_days: float = 0.0,
    failure_probability: float = 0.0,
    confidence: float = 0.0,
    correlation_id: str | None = None,
    **kwargs: Any,
) -> Event:
    """Dispatch a prediction.completed event."""
    return await dispatch_event(
        event_type="prediction.completed",
        category=EventCategory.PREDICTION,
        source="predictions",
        data={
            "prediction_id": prediction_id,
            "tower_id": tower_id,
            "component": component,
            "rul_days": rul_days,
            "failure_probability": failure_probability,
            "confidence": confidence,
        },
        correlation_id=correlation_id,
        tower_id=tower_id,
        **kwargs,
    )


async def dispatch_health_updated(
    tower_id: str,
    previous_score: float,
    new_score: float,
    components: dict[str, float] | None = None,
    correlation_id: str | None = None,
    **kwargs: Any,
) -> Event:
    """Dispatch a health.updated event."""
    delta = new_score - previous_score
    return await dispatch_event(
        event_type="health.updated",
        category=EventCategory.MAINTENANCE,
        source="health",
        data={
            "tower_id": tower_id,
            "previous_score": previous_score,
            "new_score": new_score,
            "delta": delta,
            "components": components or {},
        },
        correlation_id=correlation_id,
        tower_id=tower_id,
        **kwargs,
    )


async def dispatch_risk_changed(
    tower_id: str,
    previous_level: str,
    new_level: str,
    risk_score: float = 0.0,
    contributing_factors: list[str] | None = None,
    correlation_id: str | None = None,
    **kwargs: Any,
) -> Event:
    """Dispatch a risk.changed event."""
    return await dispatch_event(
        event_type="risk.changed",
        category=EventCategory.MAINTENANCE,
        source="risk",
        data={
            "tower_id": tower_id,
            "previous_level": previous_level,
            "new_level": new_level,
            "risk_score": risk_score,
            "contributing_factors": contributing_factors or [],
        },
        correlation_id=correlation_id,
        tower_id=tower_id,
        **kwargs,
    )


async def dispatch_report_generated(
    report_id: str,
    tower_id: str,
    report_type: str = "",
    gcs_path: str = "",
    page_count: int = 0,
    correlation_id: str | None = None,
    **kwargs: Any,
) -> Event:
    """Dispatch a report.generated event."""
    return await dispatch_event(
        event_type="report.generated",
        category=EventCategory.WORKFLOW,
        source="reports",
        data={
            "report_id": report_id,
            "tower_id": tower_id,
            "report_type": report_type,
            "gcs_path": gcs_path,
            "page_count": page_count,
        },
        correlation_id=correlation_id,
        tower_id=tower_id,
        **kwargs,
    )


async def dispatch_maintenance_scheduled(
    maintenance_id: str,
    tower_id: str,
    component: str = "",
    scheduled_date: str = "",
    priority: str = "",
    correlation_id: str | None = None,
    **kwargs: Any,
) -> Event:
    """Dispatch a maintenance.scheduled event."""
    return await dispatch_event(
        event_type="maintenance.scheduled",
        category=EventCategory.MAINTENANCE,
        source="maintenance",
        data={
            "maintenance_id": maintenance_id,
            "tower_id": tower_id,
            "component": component,
            "scheduled_date": scheduled_date,
            "priority": priority,
        },
        correlation_id=correlation_id,
        tower_id=tower_id,
        **kwargs,
    )


async def dispatch_workflow_state_changed(
    workflow_id: str,
    previous_status: str,
    new_status: str,
    current_step: str | None = None,
    progress: float = 0.0,
    correlation_id: str | None = None,
    **kwargs: Any,
) -> Event:
    """Dispatch a workflow.state_changed event."""
    return await dispatch_event(
        event_type="workflow.state_changed",
        category=EventCategory.WORKFLOW,
        source="orchestrator",
        data={
            "workflow_id": workflow_id,
            "previous_status": previous_status,
            "new_status": new_status,
            "current_step": current_step,
            "progress": progress,
        },
        correlation_id=correlation_id,
        workflow_id=workflow_id,
        **kwargs,
    )
