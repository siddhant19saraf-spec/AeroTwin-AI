"""Agent runner — programmatic execution of the multi-agent pipeline."""

import uuid
from collections.abc import AsyncGenerator

from google.adk.apps import App
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from app.agents.orchestrator import root_agent
from app.agents.plugins.approval_plugin import ApprovalPlugin
from app.agents.plugins.logging_plugin import LoggingPlugin

APP_NAME = "agents"


async def run_inspection_pipeline(
    user_message: str,
    user_id: str | None = None,
    session_id: str | None = None,
) -> AsyncGenerator[dict, None]:
    """Execute the full multi-agent inspection pipeline.

    Creates an ADK session and runs the SequentialAgent orchestrator,
    yielding events as they are produced.

    Args:
        user_message: The user's inspection request text.
        user_id: Optional user identifier (auto-generated if None).
        session_id: Optional session identifier (auto-generated if None).

    Yields:
        dict representations of each event produced by the agent run.
    """
    uid = user_id or str(uuid.uuid4())
    sid = session_id or str(uuid.uuid4())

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

    async for event in runner.run_async(
        user_id=uid,
        session_id=sid,
        new_message=types.Content(
            role="user",
            parts=[types.Part.from_text(text=user_message)],
        ),
    ):
        yield {
            "author": event.author,
            "is_final": event.is_final_response(),
            "content": event.content.parts[0].text if event.content and event.content.parts else None,
            "actions": str(event.actions) if event.actions else None,
        }
