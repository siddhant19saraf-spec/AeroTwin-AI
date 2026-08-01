"""Synchronization Pipeline — the core workflow that connects all twin subsystems.

When triggered (e.g., by a completed inspection), the pipeline:
1. Collects current tower data (defects, inspections, maintenance)
2. Computes health scores via HealthScoreCalculator
3. Computes risk assessment via RiskCalculator
4. Records timeline events via TimelineEngine
5. Creates a new twin state snapshot with version bump
6. Returns the updated twin state with health, risk, and events

This pipeline is called by:
- The ADK digital_twin_agent after inspection completes
- The FastAPI /sync endpoint (manual trigger)
- Internal event listeners (future: Pub/Sub, webhooks)
"""

from dataclasses import dataclass, field
from uuid import UUID

from app.twin.config import get_twin_settings
from app.twin.health.calculator import HealthInput, HealthScoreCalculator
from app.twin.models.enums import SyncEventType
from app.twin.models.schemas import SyncResult
from app.twin.risk.calculator import RiskCalculator, RiskInput
from app.twin.timeline.engine import TimelineEngine, TimelineInput


@dataclass
class SyncInput:
    tower_id: UUID
    active_defects: list[dict] = field(default_factory=list)
    days_since_last_inspection: int = 0
    days_since_last_maintenance: int = 0
    overdue_maintenance_count: int = 0
    weather_deterioration_factor: float = 0.0
    weather_risk_score: float = 0.0
    structural_score: float = 100.0
    electrical_score: float = 100.0
    mechanical_score: float = 100.0
    environmental_score: float = 100.0
    communication_score: float = 100.0
    twin_age_days: int = 0
    trigger_event: str = "manual_update"
    created_by_agent: str | None = None


class SyncPipeline:
    """End-to-end sync pipeline: defects → health → risk → timeline → snapshot.

    Usage:
        pipeline = SyncPipeline()
        result = await pipeline.run(SyncInput(tower_id=..., ...))
    """

    def __init__(
        self,
        health_calculator: HealthScoreCalculator | None = None,
        risk_calculator: RiskCalculator | None = None,
        timeline: TimelineEngine | None = None,
    ) -> None:
        self._settings = get_twin_settings()
        self._health = health_calculator or HealthScoreCalculator()
        self._risk = risk_calculator or RiskCalculator()
        self._timeline = timeline or TimelineEngine()

    async def run(self, inp: SyncInput) -> SyncResult:
        events_emitted: list[str] = []

        health_result = self._health.calculate(
            HealthInput(
                structural_score=inp.structural_score,
                electrical_score=inp.electrical_score,
                mechanical_score=inp.mechanical_score,
                environmental_score=inp.environmental_score,
                communication_score=inp.communication_score,
                active_defects=inp.active_defects,
                days_since_last_inspection=inp.days_since_last_inspection,
                days_since_last_maintenance=inp.days_since_last_maintenance,
                overdue_maintenance_count=inp.overdue_maintenance_count,
                weather_deterioration_factor=inp.weather_deterioration_factor,
            )
        )

        if self._settings.sync_emit_events:
            await self._timeline.record_event(
                TimelineInput(
                    tower_id=inp.tower_id,
                    event_type=SyncEventType.health_recalculated,
                    description=f"Health score recalculated: {health_result.overall_score:.1f} ({health_result.overall_status.value})",
                    severity=health_result.overall_status.value,
                    actor=inp.created_by_agent or "system",
                    details={
                        "health_score": round(health_result.overall_score, 2),
                        "status": health_result.overall_status.value,
                        "component_scores": health_result.component_scores,
                    },
                )
            )
            events_emitted.append("health_recalculated")

        risk_result = self._risk.calculate(
            RiskInput(
                active_defects=inp.active_defects,
                health_score=health_result.overall_score,
                days_since_last_maintenance=inp.days_since_last_maintenance,
                overdue_maintenance_count=inp.overdue_maintenance_count,
                weather_risk_score=inp.weather_risk_score,
                twin_age_days=inp.twin_age_days,
            )
        )

        if self._settings.sync_emit_events:
            await self._timeline.record_event(
                TimelineInput(
                    tower_id=inp.tower_id,
                    event_type=SyncEventType.risk_recalculated,
                    description=f"Risk assessment: {risk_result.risk_score:.1f} ({risk_result.risk_level.value})",
                    severity=risk_result.risk_level.value,
                    actor=inp.created_by_agent or "system",
                    details={
                        "risk_score": round(risk_result.risk_score, 2),
                        "risk_level": risk_result.risk_level.value,
                        "factors": risk_result.factors,
                    },
                )
            )
            events_emitted.append("risk_recalculated")

        if self._settings.sync_create_snapshot_on_inspection:
            await self._timeline.record_event(
                TimelineInput(
                    tower_id=inp.tower_id,
                    event_type=SyncEventType.twin_snapshot_created,
                    description=f"Twin snapshot created after {inp.trigger_event}",
                    actor=inp.created_by_agent or "system",
                    details={
                        "trigger_event": inp.trigger_event,
                        "health_score": round(health_result.overall_score, 2),
                        "risk_score": round(risk_result.risk_score, 2),
                    },
                )
            )
            events_emitted.append("twin_snapshot_created")

        return SyncResult(
            tower_id=inp.tower_id,
            version=0,
            health_score=round(health_result.overall_score, 2),
            risk_score=round(risk_result.risk_score, 2),
            risk_level=risk_result.risk_level.value,
            events_emitted=events_emitted,
            status="completed",
            message=f"Health: {health_result.overall_score:.1f}, Risk: {risk_result.risk_score:.1f} ({risk_result.risk_level.value})",
        )
