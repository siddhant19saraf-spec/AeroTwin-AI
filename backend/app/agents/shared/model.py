"""Central agent model configuration (D16).

All ADK agents must derive their model from settings so that
AGENT_MODEL / settings.agent_model is honored instead of hardcoded model
strings drifting across agent modules.
"""

from functools import lru_cache

from app.config import get_settings


@lru_cache(maxsize=1)
def get_agent_model() -> str:
    """Return the configured Gemini model name for ADK agents."""
    return get_settings().agent_model
