"""Graceful degradation — per-component policy registry and status.

Phase D14: Enterprise Observability & SRE.

The DegradationManager tracks which platform components are currently
degraded (e.g. after a critical alert fired) and which recovery strategy
applies. Critical alerts mark components degraded; recovery clears them.
The dashboard exposes the current degradation state via /ops/reliability.
"""

import threading
import time
from dataclasses import dataclass
from typing import Any

import structlog

logger = structlog.get_logger(__name__)


@dataclass
class DegradationPolicy:
    """Recovery/fallback strategy for a component."""

    component: str
    strategy: str = "fallback"  # fallback | circuit_open | disabled
    fallback: Any = None
    description: str = ""


@dataclass
class _DegradedState:
    reason: str
    since: float
    strategy: str = "fallback"


class DegradationManager:
    """Tracks degraded components and their recovery policies."""

    def __init__(self) -> None:
        self._policies: dict[str, DegradationPolicy] = {}
        self._degraded: dict[str, _DegradedState] = {}
        self._lock = threading.Lock()

    def register(self, policy: DegradationPolicy) -> None:
        with self._lock:
            self._policies[policy.component] = policy

    def mark_degraded(self, component: str, reason: str) -> None:
        with self._lock:
            if component in self._degraded:
                self._degraded[component].reason = reason
                return
            self._degraded[component] = _DegradedState(
                reason=reason,
                since=time.time(),
                strategy=self._policy_for(component).strategy,
            )
            logger.warning("component_degraded", component=component, reason=reason)

    def recover(self, component: str) -> None:
        with self._lock:
            if component in self._degraded:
                self._degraded.pop(component, None)
                logger.info("component_recovered", component=component)

    def is_degraded(self, component: str) -> bool:
        with self._lock:
            return component in self._degraded

    def _policy_for(self, component: str) -> DegradationPolicy:
        return self._policies.get(component, DegradationPolicy(component=component))

    def list_status(self) -> list[dict[str, Any]]:
        with self._lock:
            return [
                {
                    "component": component,
                    "degraded": True,
                    "strategy": state.strategy,
                    "reason": state.reason,
                    "since": state.since,
                }
                for component, state in sorted(self._degraded.items())
            ]

    def list_policies(self) -> list[dict[str, Any]]:
        with self._lock:
            return [
                {
                    "component": policy.component,
                    "strategy": policy.strategy,
                    "description": policy.description,
                }
                for policy in sorted(self._policies.values(), key=lambda p: p.component)
            ]

    def reset(self) -> None:
        with self._lock:
            self._degraded.clear()


_degradation_manager: DegradationManager | None = None


def get_degradation_manager() -> DegradationManager:
    global _degradation_manager
    if _degradation_manager is None:
        _degradation_manager = DegradationManager()
        _register_default_policies(_degradation_manager)
    return _degradation_manager


def _register_default_policies(manager: DegradationManager) -> None:
    defaults = [
        DegradationPolicy(
            component="database",
            strategy="fallback",
            description="Return cached data / stale read when DB is unavailable",
        ),
        DegradationPolicy(
            component="vision",
            strategy="fallback",
            description="Queue inspection jobs for later processing",
        ),
        DegradationPolicy(
            component="prediction",
            strategy="fallback",
            description="Serve last known predictions instead of live inference",
        ),
        DegradationPolicy(
            component="twin",
            strategy="fallback",
            description="Serve last synchronized twin snapshot",
        ),
        DegradationPolicy(
            component="agents",
            strategy="disabled",
            description="Disable AI agent execution until recovered",
        ),
        DegradationPolicy(
            component="mlops",
            strategy="circuit_open",
            description="Open circuit breaker on ML lifecycle calls",
        ),
        DegradationPolicy(
            component="realtime",
            strategy="fallback",
            description="Client-side polling fallback when WS unavailable",
        ),
        DegradationPolicy(
            component="api",
            strategy="fallback",
            description="Return structured errors instead of raising 5xx",
        ),
    ]
    for policy in defaults:
        manager.register(policy)
