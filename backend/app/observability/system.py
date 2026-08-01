"""System metrics sampling — CPU, memory, disk, network, GPU.

Uses psutil for cross-platform collection with graceful degradation:
if psutil (or any subsystem) is unavailable, values are reported as None
so downstream consumers (dashboards, alert rules) can skip them.

Phase D14: Enterprise Observability & SRE.
"""

import os
import subprocess
import time
from dataclasses import dataclass
from typing import Any

import structlog

logger = structlog.get_logger(__name__)

try:  # pragma: no cover - import guard
    import psutil

    _PSUTIL_AVAILABLE = True
except ImportError:  # pragma: no cover
    psutil = None  # type: ignore[assignment]
    _PSUTIL_AVAILABLE = False


@dataclass
class NetworkRate:
    """Network byte rates between two samples."""

    bytes_sent_per_sec: float = 0.0
    bytes_recv_per_sec: float = 0.0


class SystemMetricsSampler:
    """Collects host-level and process-level system metrics."""

    def __init__(self) -> None:
        self._last_net: tuple[int, int] | None = None
        self._last_net_time: float | None = None
        self._net_rate: NetworkRate = NetworkRate()

    def _network_rate(self) -> NetworkRate:
        if psutil is None:
            return NetworkRate()
        try:
            counters = psutil.net_io_counters()
            now = time.monotonic()
            if self._last_net is not None and self._last_net_time is not None:
                dt = now - self._last_net_time
                if dt > 0:
                    self._net_rate = NetworkRate(
                        bytes_sent_per_sec=max(0.0, (counters.bytes_sent - self._last_net[0]) / dt),
                        bytes_recv_per_sec=max(0.0, (counters.bytes_recv - self._last_net[1]) / dt),
                    )
            self._last_net = (counters.bytes_sent, counters.bytes_recv)
            self._last_net_time = now
        except Exception:
            pass
        return self._net_rate

    def _gpu_metrics(self) -> dict[str, Any] | None:
        """Query NVIDIA GPU utilization via nvidia-smi when present."""
        try:
            result = subprocess.run(
                [
                    "nvidia-smi",
                    "--query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu",
                    "--format=csv,noheader,nounits",
                ],
                capture_output=True,
                text=True,
                timeout=2,
                check=False,
            )
            if result.returncode != 0 or not result.stdout.strip():
                return None
            values = result.stdout.strip().splitlines()[0].split(",")
            if len(values) < 4:
                return None
            return {
                "utilization_percent": float(values[0].strip()),
                "memory_used_mb": float(values[1].strip()),
                "memory_total_mb": float(values[2].strip()),
                "temperature_c": float(values[3].strip()),
            }
        except Exception:
            return None

    async def sample(self) -> dict[str, Any]:
        """Collect one snapshot of system metrics."""
        data: dict[str, Any] = {"psutil_available": _PSUTIL_AVAILABLE}

        if psutil is None:
            data["cpu"] = None
            data["memory"] = None
            data["disk"] = None
            data["network"] = None
            data["process"] = None
            data["gpu"] = None
            data["collected_at"] = time.time()
            return data

        try:
            cpu = psutil.cpu_percent(interval=0.1)
            data["cpu"] = {
                "percent": cpu,
                "cores": psutil.cpu_count(logical=True) or 0,
                "physical_cores": psutil.cpu_count(logical=False) or 0,
            }
        except Exception:
            data["cpu"] = None
        try:
            if hasattr(os, "getloadavg"):
                data["load_avg"] = [round(v, 2) for v in os.getloadavg()]
        except Exception:
            data["load_avg"] = None

        try:
            vm = psutil.virtual_memory()
            data["memory"] = {
                "total_mb": round(vm.total / (1024**2), 1),
                "used_mb": round(vm.used / (1024**2), 1),
                "available_mb": round(vm.available / (1024**2), 1),
                "percent": vm.percent,
            }
        except Exception:
            data["memory"] = None

        try:
            disk = psutil.disk_usage(os.getcwd().split("\\")[0] + "\\" if os.name == "nt" else "/")
            data["disk"] = {
                "total_gb": round(disk.total / (1024**3), 1),
                "used_gb": round(disk.used / (1024**3), 1),
                "free_gb": round(disk.free / (1024**3), 1),
                "percent": disk.percent,
            }
        except Exception:
            data["disk"] = None

        try:
            rate = self._network_rate()
            data["network"] = {
                "bytes_sent_per_sec": round(rate.bytes_sent_per_sec, 1),
                "bytes_recv_per_sec": round(rate.bytes_recv_per_sec, 1),
            }
        except Exception:
            data["network"] = None

        try:
            proc = psutil.Process()
            data["process"] = {
                "cpu_percent": proc.cpu_percent(interval=None) or 0.0,
                "memory_rss_mb": round(proc.memory_info().rss / (1024**2), 1),
                "threads": proc.num_threads(),
                "open_files": len(proc.open_files() or []),
            }
        except Exception:
            data["process"] = None

        data["gpu"] = self._gpu_metrics()
        data["collected_at"] = time.time()
        return data


_sampler: SystemMetricsSampler | None = None


def get_system_metrics_sampler() -> SystemMetricsSampler:
    global _sampler
    if _sampler is None:
        _sampler = SystemMetricsSampler()
    return _sampler
