"""Metrics API routes."""

from fastapi import APIRouter, Query

from app.metrics.collector import get_metrics_collector
from app.metrics.models import MetricsSummary, WorkflowMetrics

router = APIRouter(tags=["metrics"])


@router.get("/summary", response_model=MetricsSummary)
async def get_metrics_summary() -> MetricsSummary:
    """Return a summary of all system metrics."""
    collector = get_metrics_collector()
    return await collector.get_summary()


@router.get("/workflows", response_model=list[WorkflowMetrics])
async def get_workflow_metrics() -> list[WorkflowMetrics]:
    """Return per-workflow-type performance metrics."""
    collector = get_metrics_collector()
    return await collector.get_workflow_metrics()


@router.get("/{name}")
async def get_metric_by_name(
    name: str,
    agg_function: str = Query("avg", description="Aggregation function: avg, sum, min, max, count"),
) -> dict:
    """Return metric data for a given metric name."""
    collector = get_metrics_collector()
    metrics = await collector.get_metric(name=name, agg_function=agg_function)
    return {
        "name": name,
        "count": len(metrics),
        "metrics": [m.dict() for m in metrics],
    }


@router.get("")
async def list_metric_names() -> dict:
    """Return all available metric names."""
    collector = get_metrics_collector()
    metrics = await collector.get_metric(name="")  # not ideal
    return {"metric_names": list(collector._metrics.keys())}
