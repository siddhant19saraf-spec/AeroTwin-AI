"""Automatic post-mission pipeline trigger.

Listens for mission:completed events on the event bus and
automatically runs the full AI inspection pipeline.
"""

import asyncio
import logging

logger = logging.getLogger(__name__)


class MissionPipelineTrigger:
    """Listens to mission completion events and triggers the AI pipeline."""

    def __init__(self):
        self._task: asyncio.Task | None = None
        self._running = False

    async def start(self):
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._listen_loop())
        logger.info("Mission pipeline trigger started")

    async def stop(self):
        self._running = False
        if self._task and not self._task.done():
            self._task.cancel()

    async def _listen_loop(self):
        """Listen for mission events and trigger pipeline."""
        try:
            from app.events.bus import get_event_bus
            event_bus = get_event_bus()

            async for event in event_bus.subscribe(categories=["mission"]):
                if not self._running:
                    break
                if event.name == "completed":
                    mission_id = event.data.get("mission_id", "")
                    drone_id = event.data.get("drone_id", "")
                    tower_id = event.data.get("tower_id", "")
                    image_ids = event.data.get("image_ids", [])
                    if mission_id and tower_id:
                        logger.info("Mission completed event: %s — starting pipeline", mission_id)
                        asyncio.create_task(self._execute_pipeline(mission_id, drone_id, tower_id, image_ids))
        except ImportError:
            logger.warning("Event bus not available — pipeline trigger disabled")
        except Exception as e:
            logger.error("Pipeline trigger error: %s", e)
        finally:
            self._running = False

    async def _execute_pipeline(self, mission_id: str, drone_id: str, tower_id: str, image_ids: list[str]):
        """Execute the full AI pipeline asynchronously."""
        try:
            from app.agents.mission_pipeline_agent import get_mission_pipeline
            pipeline = get_mission_pipeline()
            results = await pipeline.run_pipeline(mission_id, drone_id, tower_id, image_ids)
            logger.info("Pipeline results for %s: %s", mission_id, results.get("status"))
        except Exception as e:
            logger.error("Pipeline execution failed for %s: %s", mission_id, e)


_pipeline_trigger: MissionPipelineTrigger | None = None


def get_mission_pipeline_trigger() -> MissionPipelineTrigger:
    global _pipeline_trigger
    if _pipeline_trigger is None:
        _pipeline_trigger = MissionPipelineTrigger()
    return _pipeline_trigger
