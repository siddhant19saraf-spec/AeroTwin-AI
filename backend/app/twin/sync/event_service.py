"""SyncEventService — auto-triggers digital twin sync from system events.

Subscribes to the event bus for:
- vision.inspection_completed
- mission.completed
- maintenance.completed
- manual_update

On each event, it runs the full sync pipeline and persists results.
"""

from uuid import UUID

import structlog

from app.twin.config import get_twin_settings
from app.twin.engine import TwinEngine
from app.twin.sync.pipeline import SyncInput

logger = structlog.get_logger(__name__)


class SyncEventService:
    """Listens for system events and triggers twin sync automatically."""

    def __init__(
        self,
        engine: TwinEngine | None = None,
    ) -> None:
        self._settings = get_twin_settings()
        self._engine = engine or TwinEngine()
        self._event_bus = None
        self._running = False

    async def start(self) -> None:
        if self._running:
            return
        self._running = True
        from app.events.bus import get_event_bus as _get_event_bus
        self._event_bus = _get_event_bus()
        self._event_bus.subscribe("vision.inspection_completed", self._on_vision_completed)
        self._event_bus.subscribe("mission.completed", self._on_mission_completed)
        self._event_bus.subscribe("maintenance.completed", self._on_maintenance_completed)
        self._event_bus.subscribe("twin.manual_update", self._on_manual_update)
        logger.info("sync_event_service_started")

    async def stop(self) -> None:
        if not self._running:
            return
        self._event_bus.unsubscribe("vision.inspection_completed", self._on_vision_completed)
        self._event_bus.unsubscribe("mission.completed", self._on_mission_completed)
        self._event_bus.unsubscribe("maintenance.completed", self._on_maintenance_completed)
        self._event_bus.unsubscribe("twin.manual_update", self._on_manual_update)
        self._running = False
        logger.info("sync_event_service_stopped")

    async def _on_vision_completed(self, event: dict) -> None:
        tower_id = event.get("tower_id")
        if not tower_id:
            return
        defects = event.get("defects", [])
        detection_count = event.get("detection_count", 0)
        logger.info("sync_trigger_vision_completed", tower_id=tower_id, defects=detection_count)
        inp = SyncInput(
            tower_id=UUID(tower_id) if isinstance(tower_id, str) else tower_id,
            active_defects=defects,
            trigger_event="vision_inspection_completed",
            created_by_agent="vision_engine",
        )
        await self._engine.sync(inp)

    async def _on_mission_completed(self, event: dict) -> None:
        tower_id = event.get("tower_id")
        if not tower_id:
            return
        logger.info("sync_trigger_mission_completed", tower_id=tower_id)
        inp = SyncInput(
            tower_id=UUID(tower_id) if isinstance(tower_id, str) else tower_id,
            trigger_event="mission_completed",
            created_by_agent="mission_planner",
        )
        await self._engine.sync(inp)

    async def _on_maintenance_completed(self, event: dict) -> None:
        tower_id = event.get("tower_id")
        if not tower_id:
            return
        logger.info("sync_trigger_maintenance_completed", tower_id=tower_id)
        inp = SyncInput(
            tower_id=UUID(tower_id) if isinstance(tower_id, str) else tower_id,
            trigger_event="maintenance_completed",
            created_by_agent="maintenance_scheduler",
        )
        await self._engine.sync(inp)

    async def _on_manual_update(self, event: dict) -> None:
        tower_id = event.get("tower_id")
        if not tower_id:
            return
        logger.info("sync_trigger_manual_update", tower_id=tower_id)
        inp = SyncInput(
            tower_id=UUID(tower_id) if isinstance(tower_id, str) else tower_id,
            active_defects=event.get("defects", []),
            trigger_event="manual_update",
            created_by_agent=event.get("created_by_agent", "operator"),
        )
        await self._engine.sync(inp)


_sync_event_service: SyncEventService | None = None


def get_sync_event_service() -> SyncEventService:
    global _sync_event_service
    if _sync_event_service is None:
        _sync_event_service = SyncEventService()
    return _sync_event_service
