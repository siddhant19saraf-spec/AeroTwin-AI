"""Agent registry — inventory, health, and routing metadata for all agents."""

from dataclasses import dataclass, field
from datetime import UTC, datetime

from app.agents.shared.model import get_agent_model


@dataclass
class AgentHealth:
    """Health snapshot for a single agent."""

    status: str = "healthy"  # healthy | degraded | unhealthy | idle
    last_seen: datetime | None = None
    last_task_at: datetime | None = None
    tasks_completed: int = 0
    tasks_failed: int = 0
    avg_latency_ms: float | None = None
    error: str | None = None


@dataclass
class AgentInfo:
    """Static metadata describing an agent."""

    name: str
    display_name: str
    description: str
    capabilities: list[str] = field(default_factory=list)
    model: str | None = None  # resolves to the configured agent model
    is_root: bool = False
    input_keys: list[str] = field(default_factory=list)
    output_key: str | None = None


class AgentRegistry:
    """Registry of all agents with health tracking.

    The registry serves two purposes:
    1. Inventory: describe agents, their capabilities, and routing rules.
    2. Health: track execution statistics for the operations dashboard.
    """

    def __init__(self) -> None:
        self._agents: dict[str, AgentInfo] = {}
        self._health: dict[str, AgentHealth] = {}

    def register(self, info: AgentInfo) -> None:
        """Register an agent's static metadata."""
        self._agents[info.name] = info
        if info.name not in self._health:
            self._health[info.name] = AgentHealth()

    def register_many(self, infos: list[AgentInfo]) -> None:
        for info in infos:
            self.register(info)

    def get(self, name: str) -> AgentInfo | None:
        return self._agents.get(name)

    def list_agents(self) -> list[dict]:
        """Return all agents with health merged in."""
        result = []
        for name, info in self._agents.items():
            health = self._health.get(name, AgentHealth())
            result.append(
                {
                    "name": info.name,
                    "display_name": info.display_name,
                    "description": info.description,
                    "capabilities": info.capabilities,
                    "model": info.model or get_agent_model(),
                    "is_root": info.is_root,
                    "output_key": info.output_key,
                    "health": {
                        "status": health.status,
                        "last_seen": health.last_seen.isoformat() if health.last_seen else None,
                        "last_task_at": health.last_task_at.isoformat() if health.last_task_at else None,
                        "tasks_completed": health.tasks_completed,
                        "tasks_failed": health.tasks_failed,
                        "avg_latency_ms": health.avg_latency_ms,
                        "error": health.error,
                    },
                }
            )
        return result

    def record_start(self, name: str, latency_ms: float) -> None:
        """Record that an agent began executing a task."""
        health = self._health.setdefault(name, AgentHealth())
        health.last_seen = datetime.now(UTC)
        health.last_task_at = datetime.now(UTC)
        health.status = "running"
        health.avg_latency_ms = latency_ms

    def record_success(self, name: str, latency_ms: float) -> None:
        """Record a successful agent execution."""
        health = self._health.setdefault(name, AgentHealth())
        health.last_seen = datetime.now(UTC)
        health.tasks_completed += 1
        health.status = "healthy"
        if health.avg_latency_ms is None:
            health.avg_latency_ms = latency_ms
        else:
            health.avg_latency_ms = (health.avg_latency_ms + latency_ms) / 2

    def record_failure(self, name: str, error: str, latency_ms: float | None = None) -> None:
        """Record a failed agent execution."""
        health = self._health.setdefault(name, AgentHealth())
        health.last_seen = datetime.now(UTC)
        health.tasks_failed += 1
        health.error = error
        health.status = "degraded"

    def mark_idle(self, name: str) -> None:
        """Mark an agent as idle after workflow completion."""
        health = self._health.setdefault(name, AgentHealth())
        health.status = "idle"

    def health_summary(self) -> dict:
        """Aggregate health across all agents."""
        statuses: dict[str, int] = {}
        total_tasks = 0
        failed_tasks = 0
        for health in self._health.values():
            statuses[health.status] = statuses.get(health.status, 0) + 1
            total_tasks += health.tasks_completed + health.tasks_failed
            failed_tasks += health.tasks_failed
        return {
            "total_agents": len(self._agents),
            "healthy": statuses.get("healthy", 0),
            "running": statuses.get("running", 0),
            "idle": statuses.get("idle", 0),
            "degraded": statuses.get("degraded", 0),
            "total_tasks_executed": total_tasks,
            "total_tasks_failed": failed_tasks,
            "success_rate": round((total_tasks - failed_tasks) / max(total_tasks, 1), 4),
        }

    def find_by_capability(self, capability: str) -> list[str]:
        """Find agent names that support a given capability."""
        return [
            name for name, info in self._agents.items()
            if capability in info.capabilities
        ]


_agent_registry: AgentRegistry | None = None


def get_agent_registry() -> AgentRegistry:
    """Return the process-wide singleton agent registry."""
    global _agent_registry
    if _agent_registry is None:
        _agent_registry = AgentRegistry()
        _populate_default_registry(_agent_registry)
    return _agent_registry


def _populate_default_registry(registry: AgentRegistry) -> None:
    """Register all agents in the default pipeline."""
    registry.register_many(
        [
            AgentInfo(
                name="orchestrator",
                display_name="Master Orchestrator",
                description="Coordinates all agents, routes tasks, manages workflows.",
                capabilities=["orchestrate", "route", "recover", "schedule"],
                is_root=True,
            ),
            AgentInfo(
                name="mission_planner",
                display_name="Mission Planner",
                description="Plans drone flight missions, estimates duration, validates readiness.",
                capabilities=["plan", "estimate_duration", "validate", "waypoints"],
                output_key="mission_plan",
            ),
            AgentInfo(
                name="drone_operations",
                display_name="Drone Operations",
                description="Controls drone fleet: battery, GPS, flight limits, geofence, telemetry.",
                capabilities=["control", "telemetry", "battery", "gps", "geofence"],
                output_key="drone_status",
            ),
            AgentInfo(
                name="vision_inspector",
                display_name="Vision Inspection",
                description="Analyzes inspection images, classifies defects, requests re-inspection.",
                capabilities=["analyze", "detect", "classify", "re_inspection"],
                output_key="inspection_result",
            ),
            AgentInfo(
                name="digital_twin",
                display_name="Digital Twin",
                description="Updates asset state, compares versions, identifies degradation trends.",
                capabilities=["update_state", "compare", "trends", "health"],
                output_key="twin_state",
            ),
            AgentInfo(
                name="predictive_maintenance",
                display_name="Predictive Maintenance",
                description="Generates maintenance plans, prioritizes assets, estimates impact.",
                capabilities=["predict", "maintenance_plan", "prioritize", "impact"],
                output_key="maintenance_predictions",
            ),
            AgentInfo(
                name="weather_intelligence",
                display_name="Weather Intelligence",
                description="Retrieves weather data, assesses flight risk, recommends go/no-go.",
                capabilities=["weather", "flight_risk", "go_no_go"],
                output_key="weather_report",
            ),
            AgentInfo(
                name="safety_compliance",
                display_name="Safety & Compliance",
                description="Monitors battery, GPS, flight limits, geofence, regulatory compliance.",
                capabilities=["safety", "compliance", "geofence", "regulatory"],
                output_key="safety_assessment",
            ),
            AgentInfo(
                name="executive_reporting",
                display_name="Executive Reporting",
                description="Generates inspection summaries, maintenance reports, fleet KPIs.",
                capabilities=["report", "summary", "kpi", "insights"],
                output_key="executive_report",
            ),
            AgentInfo(
                name="notification_agent",
                display_name="Notification",
                description="Delivers critical alerts, mission updates, maintenance reminders.",
                capabilities=["notify", "alert", "remind"],
                output_key="notifications",
            ),
            AgentInfo(
                name="executive_copilot",
                display_name="Executive Copilot",
                description="Answers natural-language questions about fleet health, risk, missions, maintenance, and costs.",
                capabilities=["qa", "insights", "executive_context", "recommend"],
            ),
            AgentInfo(
                name="fleet_analyst",
                display_name="Fleet Analyst",
                description="Produces period-over-period analytics on missions, inspections, failures, and maintenance.",
                capabilities=["analytics", "trends", "benchmark"],
            ),
            AgentInfo(
                name="decision_support",
                display_name="Decision Support",
                description="Recommends capital and maintenance decisions from fleet intelligence.",
                capabilities=["recommend", "prioritize", "risk_mitigation"],
            ),
        ]
    )
