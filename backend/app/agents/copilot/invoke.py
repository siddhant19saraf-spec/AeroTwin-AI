"""Executive copilot invocation — ADK agent run with deterministic fallback.

Tries the ADK executive copilot agent (requires model credentials); when
unavailable it answers via the deterministic analyzer so the endpoint
always returns a grounded response.
"""

from __future__ import annotations

import asyncio
import logging
import os
from typing import Any

logger = logging.getLogger(__name__)

_ADK_TIMEOUT_SECONDS = 20.0


def _model_credentials_available() -> bool:
    """True when a model backend is configured (avoid hanging without keys)."""
    return bool(
        os.getenv("GOOGLE_API_KEY")
        or os.getenv("GOOGLE_GENAI_API_KEY")
        or os.getenv("GOOGLE_CLOUD_PROJECT")
    )


async def ask_executive_copilot(question: str, context: dict[str, Any]) -> dict | None:
    """Answer a natural-language question about fleet intelligence.

    Args:
        question: The user's question.
        context: build_copilot_context output (dashboard/analytics/ranking/risk).

    Returns:
        CopilotResponse-compatible dict, or None if neither the LLM path
        nor the analyzer can produce an answer.
    """
    if _model_credentials_available():
        try:
            llm_text = await _run_adk_copilot(question, context)
            if llm_text:
                base = analyze(question, context)
                base["summary"] = llm_text
                return base
        except Exception as exc:  # pragma: no cover - depends on model credentials
            logger.warning("ADK copilot unavailable, using analyzer: %s", exc)

    try:
        return analyze(question, context)
    except Exception:
        logger.exception("Copilot analyzer failed")
        return None


def analyze(question: str, context: dict[str, Any]) -> dict:
    """Deterministic answer built from executive context."""
    from app.agents.executive.copilot_analyzer import analyze_executive_question

    return analyze_executive_question(question, context)


async def _run_adk_copilot(question: str, context: dict[str, Any]) -> str | None:
    """Run the ADK executive copilot agent over the supplied context.
    Returns the LLM answer text, or None if no response was produced."""
    from google.adk.apps import App
    from google.adk.runners import Runner
    from google.adk.sessions import InMemorySessionService
    from google.genai import types

    from app.agents.executive.agents import executive_copilot_agent

    app_name = "executive"
    user_id = "executive-copilot"
    session_id = "copilot-session"

    session_service = InMemorySessionService()
    await session_service.create_session(
        app_name=app_name, user_id=user_id, session_id=session_id
    )
    session = await session_service.get_session(
        app_name=app_name, user_id=user_id, session_id=session_id
    )
    session.state["executive_context"] = context

    runner = Runner(app=App(name=app_name, root_agent=executive_copilot_agent), session_service=session_service)

    async def _collect() -> str | None:
        async for event in runner.run_async(
            user_id=user_id,
            session_id=session_id,
            new_message=types.Content(
                role="user",
                parts=[types.Part.from_text(text=question)],
            ),
        ):
            if event.is_final_response() and event.content and event.content.parts:
                text = event.content.parts[0].text
                if text:
                    return text
        return None

    return await asyncio.wait_for(_collect(), timeout=_ADK_TIMEOUT_SECONDS)
