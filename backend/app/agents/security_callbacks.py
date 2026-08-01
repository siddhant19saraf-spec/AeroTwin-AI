"""
AeroTwin AI — Google ADK Security Callbacks

Zero-Trust hooks applied to every ADK agent:

- ``before_model_callback`` — prompt-injection detection before the model
  runs; sensitive data (PII, credentials) is redacted from user content.
- ``before_tool_callback`` — least-privilege tool gating: interactive user
  tool calls are checked against the caller's RBAC permissions held in
  session state. Denials are short-circuited and audited.
- ``after_tool_callback`` — every tool invocation is written to the
  compliance audit trail (actor, tool, args, result).

Wiring: spread ``security_callback_kwargs()`` into any ``LlmAgent``
constructor::

    from app.agents.security_callbacks import security_callback_kwargs

    my_agent = LlmAgent(
        name="my_agent",
        model="...",
        instruction="...",
        tools=[...],
        **security_callback_kwargs(),
    )

Callback signatures follow the installed google.adk contract:
- before_model: ``(*, callback_context, llm_request) -> LlmResponse | None``
  (a returned LlmResponse short-circuits the model call).
- before_tool: ``(*, tool, args, tool_context) -> dict | None``
  (a returned dict becomes the tool response, skipping execution).
- after_tool: ``(*, tool, args, tool_context, tool_response) -> Any``
"""

from typing import Any

from google.adk.models.llm_response import LlmResponse
from google.genai import types as genai_types

from app.audit.recorder import record_audit_entry
from app.security.ai_security import get_ai_security_filter


def security_callback_kwargs() -> dict[str, Any]:
    """Keyword args to spread into an LlmAgent constructor."""
    return {
        "before_model_callback": before_model_callback,
        "before_tool_callback": before_tool_callback,
        "after_tool_callback": after_tool_callback,
    }


async def _audit(action: str, *, resource_type: str = "agent",
                 resource_id: str | None = None, actor: str = "agent",
                 actor_type: str = "agent", details: str | None = None,
                 input_data: dict | None = None, output_data: dict | None = None,
                 status: str = "success", agent: str | None = None,
                 context=None) -> None:
    """Audit an agent security event (best-effort, never raises)."""
    try:
        agent_name = agent
        if agent_name is None and context is not None:
            agent_name = getattr(context, "agent_name", None)
        await record_audit_entry(
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            actor=actor,
            actor_type=actor_type,
            agent=agent_name,
            details=details,
            input_data=input_data or {},
            output_data=output_data or {},
            status=status,
        )
    except Exception:
        # Audit failures must never break agent execution.
        pass


async def before_model_callback(*, callback_context, llm_request) -> LlmResponse | None:
    """Block prompt-injection attempts and redact sensitive data."""
    security = get_ai_security_filter()
    for content in getattr(llm_request, "contents", []) or []:
        if getattr(content, "role", None) != "user":
            continue
        for part in getattr(content, "parts", []) or []:
            text = getattr(part, "text", None)
            if not text:
                continue

            safe, reason = await security.check_prompt_injection(text)
            if not safe:
                await _audit(
                    action="agent.security.prompt_injection_blocked",
                    resource_type="agent",
                    actor="agent",
                    actor_type="agent",
                    details=f"Prompt injection blocked: {reason}",
                    input_data={"prompt": text[:500]},
                    status="denied",
                )
                return LlmResponse(
                    content=genai_types.Content(
                        parts=[genai_types.Part(text="I cannot process this request.")]
                    ),
                    error_message="Prompt injection attempt blocked by security policy",
                )

            filtered = await security.filter_sensitive_data(text)
            if filtered != text:
                try:
                    part.text = filtered
                except Exception:
                    pass
                await _audit(
                    action="agent.security.sensitive_data_redacted",
                    resource_type="agent",
                    actor="agent",
                    actor_type="agent",
                    details="Sensitive data redacted from user prompt",
                    status="warning",
                )
    return None


async def before_tool_callback(*, tool, args: dict, tool_context) -> dict | None:
    """Gate interactive tool calls by the caller's RBAC permissions."""
    state = getattr(tool_context, "state", None) or {}
    user_id = state.get("user_id") or getattr(tool_context, "user_id", None)

    # System/pipeline executions are gated at workflow level; only
    # interactive user tool calls are permission-checked here.
    if not user_id:
        return None

    security = get_ai_security_filter()
    role = state.get("role", "viewer")
    permissions = state.get("permissions", []) or []
    allowed, reason = await security.validate_tool_call(
        tool.name, args, role, permissions
    )
    if not allowed:
        await _audit(
            action="agent.security.tool_denied",
            resource_type="agent_tool",
            resource_id=tool.name,
            actor=user_id,
            actor_type="user",
            details=reason,
            input_data={"tool": tool.name, "role": role, "args": args or {}},
            status="denied",
            context=tool_context,
        )
        return {"error": reason}
    return None


async def after_tool_callback(*, tool, args: dict, tool_context, tool_response: Any) -> Any:
    """Write every tool invocation to the compliance audit trail."""
    state = getattr(tool_context, "state", None) or {}
    user_id = state.get("user_id") or getattr(tool_context, "user_id", None)
    output = tool_response if isinstance(tool_response, dict) else {"result": str(tool_response)[:1000]}
    await _audit(
        action=f"agent.tool.{tool.name}",
        resource_type="agent_tool",
        resource_id=tool.name,
        actor=user_id or "agent",
        actor_type="user" if user_id else "agent",
        details=f"Tool '{tool.name}' invoked",
        input_data=args or {},
        output_data=output,
        status="success",
        context=tool_context,
    )
    return tool_response
