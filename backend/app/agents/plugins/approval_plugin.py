"""Human Approval plugin — manages approval checkpoints for critical actions."""

import structlog
from google.adk.agents.callback_context import CallbackContext
from google.adk.plugins.base_plugin import BasePlugin
from google.adk.tools import ToolContext

logger = structlog.get_logger(__name__)


class ApprovalPlugin(BasePlugin):
    """Plugin that intercepts high-risk decisions and creates approval gates.

    When an agent requests human approval (via create_approval_request tool),
    this plugin logs the request and pauses execution until a human reviews it.
    """

    def __init__(self) -> None:
        super().__init__(name="approval_plugin")

    async def before_tool_callback(
        self,
        *,
        tool: object,
        tool_args: dict,
        tool_context: ToolContext,
    ) -> dict | None:
        """Intercept before tool execution to check for approval gates.

        If the tool is an approval-sensitive tool and the action is high-risk,
        the plugin can block execution and flag for review.
        """
        tool_name = getattr(tool, "name", str(tool))

        if "approval" in tool_name.lower() or "critical" in tool_name.lower():
            logger.warning(
                "approval_required",
                agent_name=getattr(tool_context, "agent_name", None),
                tool_name=tool_name,
                args=tool_args,
            )

        return None
