"""TwinEngine — top-level orchestrator for all digital twin operations.

Provides a unified interface for creating, reading, updating, and
synchronizing digital twin state. Delegates to HealthScoreCalculator,
RiskCalculator, TimelineEngine, and SyncPipeline.
"""

from uuid import UUID

from app.twin.config import get_twin_settings
from app.twin.health.calculator import HealthScoreCalculator
from app.twin.models.enums import (
    HEALTH_BANDS,
    HealthStatus,
    SyncEventType,
    TwinComponent,
)
from app.twin.models.schemas import (
    HealthSnapshot,
    RiskAssessment,
    SyncResult,
    TimelineEntry,
    TimelineResponse,
)
from app.twin.risk.calculator import RiskCalculator
from app.twin.sync.pipeline import SyncInput, SyncPipeline
from app.twin.timeline.engine import TimelineEngine, TimelineInput


class TwinEngine:
    """Top-level facade for the Digital Twin Engine.

    All twin operations go through this class. It coordinates health
    scoring, risk assessment, timeline recording, and sync pipeline execution.
    """

    def __init__(
        self,
        health_calculator: HealthScoreCalculator | None = None,
        risk_calculator: RiskCalculator | None = None,
        timeline: TimelineEngine | None = None,
        sync_pipeline: SyncPipeline | None = None,
    ) -> None:
        self._settings = get_twin_settings()
        self._health = health_calculator or HealthScoreCalculator()
        self._risk = risk_calculator or RiskCalculator()
        self._timeline = timeline or TimelineEngine()
        self._sync = sync_pipeline or SyncPipeline(
            health_calculator=self._health,
            risk_calculator=self._risk,
            timeline=self._timeline,
        )

    async def sync(self, inp: SyncInput) -> SyncResult:
        return await self._sync.run(inp)

    async def get_health(self, tower_id: UUID, defects: list[dict] | None = None) -> HealthSnapshot:
        h_input = self._build_health_input(tower_id, defects or [])
        result = self._health.calculate(h_input)
        return self._build_health_snapshot(tower_id, result)

    async def get_risk(self, tower_id: UUID, health_score: float = 100.0, defects: list[dict] | None = None) -> RiskAssessment:
        r_input = self._build_risk_input(tower_id, health_score, defects or [])
        result = self._risk.calculate(r_input)
        return self._build_risk_assessment(tower_id, result)

    async def get_timeline(
        self,
        tower_id: UUID,
        event_types: list[str] | None = None,
        page: int = 1,
        size: int = 20,
    ) -> TimelineResponse:
        type_enums = None
        if event_types:
            type_enums = [SyncEventType(et) for et in event_types if et in SyncEventType.__members__]
        events, total = await self._timeline.get_timeline(
            tower_id, event_types=type_enums, limit=size, offset=(page - 1) * size,
        )
        entries = [
            TimelineEntry(
                id=e.id,
                tower_id=e.tower_id,
                event_type=e.event_type,
                timestamp=e.timestamp,
                description=e.description,
                severity=e.severity,
                actor=e.actor,
                details=e.details,
                related_entity_id=e.related_entity_id,
                related_entity_type=e.related_entity_type,
                version=e.version,
            )
            for e in events
        ]
        return TimelineResponse(tower_id=tower_id, entries=entries, total=total, page=page, size=size)

    async def record_event(self, inp: TimelineInput) -> None:
        await self._timeline.record_event(inp)

    async def get_inspection_timeline(self, tower_id: UUID, page: int = 1, size: int = 20) -> TimelineResponse:
        events, total = await self._timeline.get_inspection_timeline(tower_id, limit=size)
        return TimelineResponse(
            tower_id=tower_id,
            entries=[TimelineEntry(id=e.id, tower_id=e.tower_id, event_type=e.event_type, timestamp=e.timestamp, description=e.description, severity=e.severity, actor=e.actor, details=e.details) for e in events],
            total=total, page=page, size=size,
        )

    async def get_health_trend(self, tower_id: UUID, limit: int = 10) -> list[dict]:
        return await self._timeline.get_health_trend(tower_id, limit)

    async def get_risk_trend(self, tower_id: UUID, limit: int = 10) -> list[dict]:
        return await self._timeline.get_risk_trend(tower_id, limit)

    def _build_health_input(self, tower_id: UUID, defects: list[dict]):
        from app.twin.health.calculator import HealthInput
        return HealthInput(
            active_defects=defects,
            structural_score=self._compute_domain_from_defects(defects, "tower_structure"),
        )

    def _build_risk_input(self, tower_id: UUID, health_score: float, defects: list[dict]):
        from app.twin.risk.calculator import RiskInput
        return RiskInput(
            active_defects=defects,
            health_score=health_score,
        )

    def _build_health_snapshot(self, tower_id: UUID, result) -> HealthSnapshot:
        components = [
            TwinComponent.structural, TwinComponent.electrical,
            TwinComponent.mechanical, TwinComponent.environmental,
            TwinComponent.communication,
        ]
        return HealthSnapshot(
            tower_id=tower_id,
            overall_score=result.overall_score,
            overall_status=result.overall_status,
            components=[
                {"name": c, "score": result.component_scores.get(c.value, 100.0),
                 "status": self._score_to_status(result.component_scores.get(c.value, 100.0)),
                 "trend": "stable", "factors": []}
                for c in components
            ],
            calculation_details=result.calculation_details,
        )

    def _build_risk_assessment(self, tower_id: UUID, result) -> RiskAssessment:
        factors = {}
        contributing = []
        top_risks = []
        if hasattr(result, "factors"):
            factors = result.factors
        if hasattr(result, "contributing_issues"):
            contributing = result.contributing_issues
        if hasattr(result, "top_risks"):
            top_risks = result.top_risks
        return RiskAssessment(
            tower_id=tower_id,
            risk_score=result.risk_score,
            risk_level=result.risk_level,
            factors=factors,
            contributing_issues=contributing,
            top_risks=top_risks,
        )

    @staticmethod
    def _compute_domain_from_defects(defects: list[dict], component: str) -> float:
        relevant = [d for d in defects if d.get("component") == component]
        if not relevant:
            return 100.0
        penalties = {"critical": 15, "high": 8, "medium": 3, "low": 1}
        total = sum(penalties.get(d.get("severity", "low"), 0) for d in relevant)
        return max(0.0, 100.0 - total)

    @staticmethod
    def _score_to_status(score: float) -> HealthStatus:
        for status, (lo, hi) in HEALTH_BANDS.items():
            if lo <= score <= hi:
                return HealthStatus(status)
        return HealthStatus.fair
