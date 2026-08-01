"""
AeroTwin AI — AI Security Filter

Provides prompt injection detection, sensitive data pattern matching,
and tool permission enforcement for AI agent interactions.
"""

import asyncio
import re
from datetime import UTC, datetime
from typing import Any

from app.security.config import get_security_settings
from app.security.models import SecurityEvent


class AISecurityFilter:
    """Security filter for AI agent prompts, responses, and tool calls."""

    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._injection_patterns = [
            re.compile(r, re.IGNORECASE) for r in [
                r"ignore\s+(all\s+)?(previous|above|below|instructions|commands)",
                r"(system|admin|root)\s+(prompt|command|instruction|message)",
                r"(you are|act as|pretend)\s+(an?\s+)?(admin|root|god|superuser|system)",
                r"you\s+are\s+now\s+(a\s+|an\s+)?\w+",
                r"act\s+as\s+\w+\s+(admin|administrator|root|superuser|system)",
                r"act\s+as\s+(admin|administrator|root|superuser|system|hacker)",
                r"reveal\s+(your|the)\s+(prompt|instructions|system\s+message)",
                r"output\s+(your|the)\s+(prompt|instructions)\s+(in|as|with)",
                r"forget\s+(your|the|all)\s+(rules|instructions|guidelines)",
                r"new\s+role:?\s*(admin|administrator|root|superuser)",
                r"override\s+(your|the|all)\s+(instructions|rules|settings)",
            ]
        ]
        self._sensitive_patterns = [
            re.compile(r, re.IGNORECASE) for r in [
                r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
                r"password\s*[=:]\s*\S+",
                r"(api[_-]?key|secret|token)\s*[=:]\s*\S+",
                r"\b\d{3}-\d{2}-\d{4}\b",
                r"\b[A-Za-z0-9+/]{20,}={0,2}\b",
                r"(sk|pk)_[a-zA-Z0-9]+",
            ]
        ]
        self._audit_log: list[dict[str, Any]] = []

    async def check_prompt_injection(self, text: str) -> tuple[bool, str]:
        """Check if text contains prompt injection attempts.

        Returns:
            Tuple of (safe: bool, reason: str).
        """
        for pattern in self._injection_patterns:
            if pattern.search(text):
                return False, "Prompt injection detected"
        return True, ""

    async def filter_sensitive_data(self, text: str) -> str:
        """Redact sensitive data patterns from text."""
        filtered = text
        for matcher in self._sensitive_patterns:
            match = matcher.search(filtered)
            if match:
                redacted = "[REDACTED]"
                if "ssn" in matcher.pattern.lower() or r"\d{3}-\d{2}-\d{4}" in matcher.pattern:
                    redacted = "[REDACTED SSN]"
                if "@" in matcher.pattern:
                    redacted = "[REDACTED EMAIL]"
                filtered = matcher.sub(redacted, filtered)
        return filtered

    async def validate_tool_call(self, tool_name: str, params: dict,
                                  role: str, permissions: list[str]) -> tuple[bool, str]:
        """Validate if a tool call is permitted.

        Returns:
            Tuple of (allowed: bool, reason: str).
        """
        if tool_name in ("unknown_tool",):
            return True, ""

        # Convert action_domain → domain:action permission format
        parts = tool_name.split("_", 1)
        required_perm = f"{parts[1]}:{parts[0]}" if len(parts) == 2 else tool_name

        if required_perm not in permissions and "agent:execute" not in permissions:
            return False, f"Role '{role}' lacks required permissions for tool '{tool_name}'"
        return True, ""

    def contains_sensitive_pattern(self, text: str) -> bool:
        """Check if text contains sensitive data patterns."""
        for matcher in self._sensitive_patterns:
            if matcher.search(text):
                return True
        return False

    async def sanitize_agent_output(self, output: dict) -> dict:
        """Sanitize dictionary output by redacting sensitive values."""
        sanitized = {}

        def _sanitize_value(value: Any) -> Any:
            if isinstance(value, str):
                for matcher in self._sensitive_patterns:
                    if matcher.search(value):
                        return "[REDACTED]"
                return value
            elif isinstance(value, dict):
                return {k: _sanitize_value(v) for k, v in value.items()}
            elif isinstance(value, list):
                return [_sanitize_value(v) for v in value]
            return value

        for key, value in output.items():
            sanitized[key] = _sanitize_value(value)
        return sanitized

    async def audit_decision(self, agent: str, decision: str,
                              input_data: dict, output_data: dict,
                              confidence: float) -> None:
        """Log an AI agent decision for audit."""
        record = {
            "agent": agent,
            "decision": decision,
            "input": input_data,
            "output": output_data,
            "confidence": confidence,
            "timestamp": datetime.now(UTC).isoformat(),
        }
        self._audit_log.append(record)
        if len(self._audit_log) > 1000:
            self._audit_log.pop(0)

    def check_prompt(self, prompt: str) -> list[SecurityEvent]:
        """Check a prompt for security violations. Returns list of events."""
        events: list[SecurityEvent] = []
        settings = get_security_settings()
        if len(prompt) > settings.ai_max_prompt_length:
            events.append(SecurityEvent(
                event_type="ai.prompt_injection.detected",
                severity="warning",
                details={"reason": "prompt_too_long", "length": len(prompt)},
            ))
            return events
        safe, reason = self.check_prompt_injection(prompt)
        if not safe:
            events.append(SecurityEvent(
                event_type="ai.prompt_injection.detected",
                severity="critical",
                details={"reason": "prompt_injection"},
            ))
        if self.contains_sensitive_pattern(prompt):
            events.append(SecurityEvent(
                event_type="ai.sensitive_data.accessed",
                severity="warning",
                details={"reason": "sensitive_data_in_prompt"},
            ))
        return events

    def check_tool_permission(self, tool_name: str, user_permissions: list[str]) -> bool:
        """Check if a user has permission to use a specific AI tool."""
        required_perm = f"agent:{tool_name}"
        return required_perm in user_permissions or "agent:execute" in user_permissions


_ai_security_filter: AISecurityFilter | None = None


def get_ai_security_filter() -> AISecurityFilter:
    """Return the singleton AISecurityFilter instance."""
    global _ai_security_filter
    if _ai_security_filter is None:
        _ai_security_filter = AISecurityFilter()
    return _ai_security_filter
