"""Google ADK Multi-Agent System — AeroTwin AI Intelligence Layer.

Provides a production-ready autonomous multi-agent system with:
- 9 specialized LlmAgents for mission planning, drone operations, inspection,
  digital twin, maintenance prediction, weather intelligence, safety
  compliance, executive reporting, and notification delivery.
- SequentialAgent orchestrator for deterministic pipeline execution.
- Enterprise orchestration infrastructure: priority task queue, shared
  context store, agent registry with health tracking, workflow engine with
  failure recovery, and typed event bus for agent collaboration.
- Shared tools for database, weather, drone telemetry, image analysis,
  reporting, risk, and notifications.
- Plugins for observability logging and human approval gates.
- FastAPI integration routes for triggering inspection workflows and
  monitoring the AI Operations Center.

Usage:
    from app.agents.orchestrator import root_agent
    # Use with ADK Runner: Runner(app=App(name="agents", root_agent=root_agent))
"""

from app.agents.api import router as agent_router
from app.agents.orchestrator import root_agent
from app.agents.orchestrator.runner import run_inspection_pipeline

__all__ = [
    "agent_router",
    "root_agent",
    "run_inspection_pipeline",
]
