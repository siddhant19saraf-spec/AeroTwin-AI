"""SITL simulation support — virtual drone for development and testing."""

import asyncio
import logging
import signal
import subprocess
import sys
from pathlib import Path

logger = logging.getLogger(__name__)


class SITLSimulator:
    """Manages PX4 SITL and ArduPilot SITL instances for testing."""

    def __init__(self):
        self._process: subprocess.Popen | None = None
        self._sim_type: str = "px4"

    async def start_px4(self, sitl_path: str | None = None) -> bool:
        self._sim_type = "px4"
        if sitl_path:
            exe = Path(sitl_path) / "bin" / "px4"
            if not exe.exists():
                logger.warning("PX4 SITL not found at %s — using simulation mode", exe)
                return await self._start_virtual()
            try:
                self._process = subprocess.Popen(
                    [str(exe), str(Path(sitl_path) / "ROMFS" / "px4fmu_common"),
                     "-s", "etc/init.d-posix/rcSDSSimulation"],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
                logger.info("PX4 SITL started (PID %d)", self._process.pid)
                await asyncio.sleep(5)
                return True
            except Exception as e:
                logger.error("Failed to start PX4 SITL: %s", e)
                return await self._start_virtual()
        return await self._start_virtual()

    async def start_ardupilot(self, sitl_path: str | None = None) -> bool:
        self._sim_type = "ardupilot"
        if sitl_path:
            exe = Path(sitl_path) / "sim_vehicle.py"
            if exe.exists():
                try:
                    self._process = subprocess.Popen(
                        [sys.executable, str(exe), "--vehicle", "ArduCopter",
                         "--map", "--console"],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    )
                    logger.info("ArduPilot SITL started (PID %d)", self._process.pid)
                    await asyncio.sleep(5)
                    return True
                except Exception as e:
                    logger.error("Failed to start ArduPilot SITL: %s", e)
        return await self._start_virtual()

    async def _start_virtual(self) -> bool:
        logger.info("Starting virtual simulated drone (no SITL binary required)")
        await asyncio.sleep(1)
        return True

    async def stop(self):
        if self._process:
            try:
                if sys.platform == "win32":
                    self._process.terminate()
                else:
                    self._process.send_signal(signal.SIGINT)
                await asyncio.sleep(2)
                if self._process.poll() is None:
                    self._process.kill()
                logger.info("SITL process stopped")
            except Exception as e:
                logger.error("Error stopping SITL: %s", e)
            self._process = None

    def is_running(self) -> bool:
        if self._process:
            return self._process.poll() is None
        return False

    def get_connection_string(self) -> str:
        if self._sim_type == "px4":
            return "udp://:14540"
        return "tcp://127.0.0.1:5760"


_sitl_simulator: SITLSimulator | None = None


def get_sitl_simulator() -> SITLSimulator:
    global _sitl_simulator
    if _sitl_simulator is None:
        _sitl_simulator = SITLSimulator()
    return _sitl_simulator
