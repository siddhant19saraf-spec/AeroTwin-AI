"""Enterprise security module for AeroTwin AI."""

import importlib
from typing import Any

_modules = {
    "SecuritySettings": "app.security.config",
    "get_security_settings": "app.security.config",
    "Role": "app.security.enums",
    "Permission": "app.security.enums",
    "SecurityEventType": "app.security.enums",
    "MFAMethod": "app.security.enums",
    "TokenType": "app.security.enums",
    "AuthProvider": "app.security.enums",
    "SecurityEvent": "app.security.models",
    "APIKey": "app.security.models",
    "PermissionCheck": "app.security.models",
    "AccessPolicy": "app.security.models",
    "SecurityContext": "app.security.models",
    "TokenBlacklist": "app.security.token_blacklist",
    "get_token_blacklist": "app.security.token_blacklist",
    "RateLimiter": "app.security.rate_limiter",
    "get_rate_limiter": "app.security.rate_limiter",
    "IdempotencyMiddleware": "app.security.idempotency",
    "get_idempotency_store": "app.security.idempotency",
    "CSRFMiddleware": "app.security.csrf",
    "APIKeyManager": "app.security.api_key_auth",
    "get_api_key_manager": "app.security.api_key_auth",
    "AISecurityFilter": "app.security.ai_security",
    "get_ai_security_filter": "app.security.ai_security",
    "SecurityMonitor": "app.security.monitoring",
    "get_security_monitor": "app.security.monitoring",
    "InputValidator": "app.security.input_validator",
    "RBACEnforcer": "app.security.rbac",
    "get_rbac_enforcer": "app.security.rbac",
    "ABACEnforcer": "app.security.abac",
    "get_abac_enforcer": "app.security.abac",
}


def __getattr__(name: str) -> Any:
    mod_path = _modules.get(name)
    if mod_path is None:
        msg = f"module {__name__!r} has no attribute {name!r}"
        raise AttributeError(msg)
    mod = importlib.import_module(mod_path)
    return getattr(mod, name)


__all__ = list(_modules.keys())
