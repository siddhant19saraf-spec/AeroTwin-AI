"""Master Orchestrator — supervises multi-agent workflows using the infra stack.

Wraps the ADK SequentialAgent pipeline with enterprise orchestration:
- Creates WorkflowExecution records in the workflow engine
- Publishes lifecycle events on the event bus
- Records per-agent health in the agent registry
- Persists agent outputs to the context store (namespaced by workflow)
- Routes monitoring tasks through the task queue

The ADK root_agent remains the execution engine; this module adds
visibility, recoverability, and collaboration on top of it.
"""

import time
import uuid
from collections.abc import AsyncGenerator
from datetime import UTC, datetime
from typing import Any

from google.adk.apps import App
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from app.agents.infra import (
    AgentEventType,
    WorkflowExecution,
    WorkflowStatus,
    get_agent_event_bus,
    get_agent_registry,
    get_context_store,
    get_workflow_engine,
)
from app.agents.orchestrator import root_agent
from app.agents.plugins.approval_plugin import ApprovalPlugin
from app.agents.plugins.logging_plugin import LoggingPlugin

APP_NAME = "agents"

AGENT_CHAIN = [
    "weather_intelligence",
    "mission_planner",
    "drone_operations",
    "vision_inspector",
    "digital_twin",
    "predictive_maintenance",
    "safety_compliance",
    "executive_reporting",
    "notification_agent",
]


def _register_workflow_executors() -> None:
    """Bind the ADK pipeline as the step executor for every agent."""
    from app.agents.orchestrator.runner import run_inspection_pipeline

    engine = get_workflow_engine()

    async def run_pipeline(context: dict[str, Any] | None = None, **kwargs: Any) -> dict:
        message = (context or {}).get("user_message") or kwargs.get("message") or "Run inspection"
        outputs: dict[str, Any] = {}
        async for event in run_inspection_pipeline(user_message=message, session_id=str(uuid.uuid4())):
            if event["is_final"] and event["content"] and event["author"]:
                outputs[event["author"]] = event["content"]
        return outputs

    for agent_name in AGENT_CHAIN:
        engine.register_step_executor(agent_name, run_pipeline)


def _ensure_registry() -> None:
    """Ensure all agents are registered for health tracking."""
    registry = get_agent_registry()
    if not registry.get("notification_agent"):
        from app.agents.infra.agent_registry import AgentInfo

        for name in AGENT_CHAIN:
            if not registry.get(name):
                registry.register(
                    AgentInfo(
                        name=name,
                        display_name=name.replace("_", " ").title(),
                        description="ADK agent in the inspection chain.",
                    )
                )


def start_workflow(name: str = "inspection-pipeline") -> WorkflowExecution:
    """Create a supervised workflow record for a new pipeline run."""
    _ensure_registry()
    _register_workflow_executors()
    return get_workflow_engine().create_workflow(name=name, agent_sequence=AGENT_CHAIN)


async def run_supervised_pipeline(
    user_message: str,
    user_id: str | None = None,
    workflow: WorkflowExecution | None = None,
) -> AsyncGenerator[dict, None]:
    """Execute the pipeline under full orchestration supervision.

    Wraps every event from the ADK run with orchestration bookkeeping:
    events are emitted downstream unchanged, while the orchestrator
    tracks agent health, publishes lifecycle events, and persists
    outputs to the context store.

    Args:
        user_message: The user's inspection request text.
        user_id: Optional user identifier.
        workflow: Pre-created workflow (created if None).

    Yields:
        dict representations of each ADK event, plus a final
        'workflow' event carrying the execution summary.
    """
    _ensure_registry()
    _register_workflow_executors()

    engine = get_workflow_engine()
    registry = get_agent_registry()
    event_bus = get_agent_event_bus()
    context_store = get_context_store()

    wf = workflow or start_workflow()
    wf_id = wf.id
    sid = wf_id
    uid = user_id or str(uuid.uuid4())

    session_service = InMemorySessionService()
    await session_service.create_session(
        app_name=APP_NAME,
        user_id=uid,
        session_id=sid,
    )

    app = App(
        name=APP_NAME,
        root_agent=root_agent,
        plugins=[LoggingPlugin(), ApprovalPlugin()],
    )
    runner = Runner(
        app=app,
        session_service=session_service,
    )

    event_bus.publish(
        AgentEventType.workflow_started, "orchestrator",
        {"workflow_id": wf_id, "message": user_message},
    )

    started_at = time.monotonic()
    seen_authors: set[str] = set()
    final_outputs: dict[str, str] = {}

    try:
        async for event in runner.run_async(
            user_id=uid,
            session_id=sid,
            new_message=types.Content(
                role="user",
                parts=[types.Part.from_text(text=user_message)],
            ),
        ):
            evt = {
                "author": event.author,
                "is_final": event.is_final_response(),
                "content": event.content.parts[0].text if event.content and event.content.parts else None,
                "actions": str(event.actions) if event.actions else None,
            }

            if evt["is_final"] and evt["content"] and evt["author"]:
                agent_name = evt["author"]
                if agent_name not in seen_authors:
                    seen_authors.add(agent_name)
                    final_outputs[agent_name] = evt["content"]
                    registry.record_success(
                        agent_name,
                        (time.monotonic() - started_at) * 1000,
                    )
                    event_bus.publish(
                        AgentEventType.agent_completed, agent_name,
                        {"workflow_id": wf_id},
                    )

            yield evt

        context_store.set("final_outputs", final_outputs, workflow_id=wf_id)
        context_store.set("user_message", user_message, workflow_id=wf_id)

        wf.status = WorkflowStatus.completed
        wf.completed_at = wf.completed_at or datetime.now(UTC)
        for agent_name in AGENT_CHAIN:
            registry.mark_idle(agent_name)
        event_bus.publish(
            AgentEventType.workflow_completed, "orchestrator",
            {
                "workflow_id": wf_id,
                "agents_run": list(seen_authors),
                "agents_total": len(AGENT_CHAIN),
            },
        )

        yield {
            "author": "orchestrator",
            "is_final": True,
            "content": None,
            "actions": None,
            "workflow": {
                "id": wf_id,
                "status": WorkflowStatus.completed.value,
                "agents_run": list(seen_authors),
                "agents_total": len(AGENT_CHAIN),
                "outputs": final_outputs,
            },
        }

    except Exception as exc:
        wf.status = WorkflowStatus.failed
        wf.error = str(exc)
        registry.record_failure("orchestrator", str(exc))
        event_bus.publish(
            AgentEventType.workflow_failed, "orchestrator",
            {"workflow_id": wf_id, "error": str(exc)},
        )
        yield {
            "author": "orchestrator",
            "is_final": True,
            "content": None,
            "actions": None,
            "workflow": {
                "id": wf_id,
                "status": WorkflowStatus.failed.value,
                "error": str(exc),
            },
        }
