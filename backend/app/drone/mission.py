"""Mission execution service — upload, execute, monitor drone missions."""

import asyncio
import logging

from app.drone.manager import get_drone_manager
from app.drone.models import MissionPlan, MissionStatus

logger = logging.getLogger(__name__)


class MissionService:
    """Orchestrates the full mission lifecycle: upload → arm → takeoff → execute → land → process."""

    def __init__(self):
        self._active_mission: MissionPlan | None = None
        self._status: MissionStatus = MissionStatus(mission_id="")
        self._listeners: list = []

    async def prepare_and_upload(self, plan: MissionPlan) -> bool:
        manager = get_drone_manager()
        drone = manager.get_drone()
        if not drone or not drone.is_connected():
            logger.error("Cannot upload mission: drone not connected")
            return False
        self._active_mission = plan
        success = await drone.upload_mission(plan.waypoints)
        if success:
            self._status = MissionStatus(
                mission_id=plan.id,
                state="uploaded",
                total_waypoints=len(plan.waypoints),
            )
            logger.info("Mission %s prepared and uploaded", plan.id)
        return success

    async def execute(self, plan: MissionPlan) -> bool:
        drone = get_drone_manager().get_drone()
        if not drone or not drone.is_connected():
            return False
        self._active_mission = plan
        armed = await drone.arm()
        if not armed:
            self._status.state = "failed"
            self._status.errors.append("Arm failed")
            return False
        await asyncio.sleep(1)
        took_off = await drone.takeoff()
        if not took_off:
            self._status.state = "failed"
            self._status.errors.append("Takeoff failed")
            return False
        await asyncio.sleep(2)
        started = await drone.start_mission()
        if not started:
            self._status.state = "failed"
            self._status.errors.append("Mission start failed")
            return False
        self._status.state = "active"
        self._mission_progress_monitor()
        logger.info("Mission %s execution started", plan.id)
        return True

    async def _mission_progress_monitor(self):
        drone = get_drone_manager().get_drone()
        while self._status.state == "active":
            if drone:
                self._status = await drone.get_mission_progress()
            if self._status.progress_percent >= 99.9:
                self._status.state = "completed"
                logger.info("Mission %s completed", self._active_mission.id if self._active_mission else "unknown")
            await asyncio.sleep(1)

    async def pause(self) -> bool:
        drone = get_drone_manager().get_drone()
        if drone:
            result = await drone.pause_mission()
            if result:
                self._status.state = "paused"
            return result
        return False

    async def resume(self) -> bool:
        drone = get_drone_manager().get_drone()
        if drone:
            result = await drone.resume_mission()
            if result:
                self._status.state = "active"
            return result
        return False

    async def cancel(self) -> bool:
        drone = get_drone_manager().get_drone()
        if drone:
            result = await drone.return_to_launch()
            if result:
                self._status.state = "cancelled"
            return result
        return False

    async def return_to_launch(self) -> bool:
        drone = get_drone_manager().get_drone()
        if drone:
            result = await drone.return_to_launch()
            if result:
                self._status.state = "returning"
            return result
        return False

    async def emergency_stop(self) -> bool:
        drone = get_drone_manager().get_drone()
        if drone:
            return await drone.emergency_stop()
        return False

    def get_status(self) -> MissionStatus:
        return self._status

    def get_active_mission(self) -> MissionPlan | None:
        return self._active_mission

    def on_status_change(self, callback):
        self._listeners.append(callback)


_mission_service: MissionService | None = None


def get_mission_service() -> MissionService:
    global _mission_service
    if _mission_service is None:
        _mission_service = MissionService()
    return _mission_service
