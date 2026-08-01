"""Observability plugin — logs agent execution, decisions, and performance metrics."""

import structlog
from google.adk.agents.callback_context import CallbackContext
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.adk.plugins.base_plugin import BasePlugin
from google.adk.tools import ToolContext

logger = structlog.get_logger(__name__)


class LoggingPlugin(BasePlugin):
    """Plugin that logs agent lifecycle events for observability.

    Records agent start/end times, model requests/responses,
    and tool execution for debugging and performance monitoring.
    """

    def __init__(self) -> None:
        super().__init__(name="logging_plugin")

    async def before_agent_callback(
        self, *, agent: object, callback_context: CallbackContext
    ) -> None:
        logger.info(
            "agent_started",
            agent_name=callback_context.agent_name,
            user_id=callback_context.user_id,
            session_id=getattr(getattr(callback_context, "session", None), "session_id", None),
        )

    async def after_agent_callback(
        self, *, agent: object, callback_context: CallbackContext
    ) -> None:
        logger.info(
            "agent_completed",
            agent_name=callback_context.agent_name,
        )

    async def before_model_callback(
        self, *, callback_context: CallbackContext, llm_request: LlmRequest
    ) -> None:
        logger.debug(
            "model_request",
            agent_name=callback_context.agent_name,
            contents_count=len(llm_request.contents) if llm_request.contents else 0,
        )

    async def after_model_callback(
        self, *, callback_context: CallbackContext, llm_response: LlmResponse
    ) -> None:
        logger.debug(
            "model_response",
            agent_name=callback_context.agent_name,
            finish_reason=str(llm_response.finish_reason) if llm_response.finish_reason else None,
        )

    async def on_tool_error_callback(
        self,
        *,
        tool: object,
        tool_args: dict,
        tool_context: ToolContext,
        error: Exception,
    ) -> None:
        logger.error(
            "tool_error",
            agent_name=tool_context.agent_name if hasattr(tool_context, "agent_name") else None,
            tool_name=getattr(tool, "name", str(tool)),
            error=str(error),
        )
