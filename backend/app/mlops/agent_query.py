"""MLOps advisor query — ADK agent run with deterministic fallback.

Tries the ADK mlops_advisor agent (requires model credentials); when
unavailable it answers via a deterministic summary of the model registry
so the endpoint always returns a grounded response.
"""

from __future__ import annotations

import asyncio
import logging
import os

logger = logging.getLogger(__name__)

_ADK_TIMEOUT_SECONDS = 20.0


def _model_credentials_available() -> bool:
    """True when a model backend is configured (avoid hanging without keys)."""
    return bool(
        os.getenv("GOOGLE_API_KEY")
        or os.getenv("GOOGLE_GENAI_API_KEY")
        or os.getenv("GOOGLE_CLOUD_PROJECT")
    )


async def ask_mlops_advisor(question: str) -> dict | None:
    """Answer a natural-language question about the model lifecycle.

    Args:
        question: The user's question about models, training, or retraining.

    Returns:
        dict with response text, or None if no answer could be produced.
    """
    if _model_credentials_available():
        try:
            llm_text = await _run_adk_advisor(question)
            if llm_text:
                return {"response": llm_text, "mode": "adk"}
        except Exception as exc:  # pragma: no cover - depends on model credentials
            logger.warning("ADK MLOps advisor unavailable, using summary: %s", exc)

    try:
        return {"response": _deterministic_summary(question), "mode": "deterministic"}
    except Exception:
        logger.exception("MLOps advisor fallback failed")
        return None


def _deterministic_summary(question: str) -> str:
    """Registry-grounded answer when the LLM path is unavailable."""
    from app.mlops.agent_tools import list_models

    lower = question.lower()
    models = list_models()
    if not models:
        return "The model registry is empty. Register a model or run a training job to begin."
    lines = [
        f"Registered models ({len(models)}):",
    ]
    for m in models:
        lines.append(
            f"- {m['name']}:{m['version']} ({m['family']}, {m['state']}, {m['task_type']})"
        )
    if "retrain" in lower or "drift" in lower:
        lines.append("Use recommend_retraining per model to assess drift and quality signals.")
    return "\n".join(lines)


async def _run_adk_advisor(question: str) -> str | None:
    """Run the ADK mlops_advisor agent over the supplied question."""
    from google.adk.apps import App
    from google.adk.runners import Runner
    from google.adk.sessions import InMemorySessionService
    from google.genai import types

    from app.mlops.agent import mlops_advisor_agent

    app_name = "mlops"
    user_id = "mlops-advisor"
    session_id = "advisor-session"

    session_service = InMemorySessionService()
    await session_service.create_session(
        app_name=app_name, user_id=user_id, session_id=session_id
    )

    runner = Runner(
        app=App(name=app_name, root_agent=mlops_advisor_agent),
        session_service=session_service,
    )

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
