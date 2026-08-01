"""
AeroTwin AI — Security Configuration

Typed configuration for all security-related settings using pydantic-settings.
All env vars are prefixed with AEROTWIN_SECURITY_.

Design:
- Separate security config keeps auth concerns isolated from app config.
- Follows the same pattern as app/config.py (BaseSettings, lru_cache).
- Sensible defaults for development; harden for production.
"""

from functools import lru_cache
from typing import ClassVar

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class SecuritySettings(BaseSettings):
    """Security settings loaded from AEROTWIN_SECURITY_* environment variables."""

    model_config: ClassVar[SettingsConfigDict] = SettingsConfigDict(
        env_prefix="AEROTWIN_SECURITY_",
        env_file=".env",
        extra="ignore",
    )

    # Argon2 hashing
    argon2_time_cost: int = Field(default=2, ge=1, le=10)
    argon2_memory_cost: int = Field(default=19456, ge=8192, le=131072)
    argon2_parallelism: int = Field(default=1, ge=1, le=16)

    # Account lockout
    max_login_attempts: int = Field(default=5, ge=1, le=20)
    lockout_minutes: int = Field(default=15, ge=1, le=1440)

    # Session management
    max_sessions_per_user: int = Field(default=5, ge=1, le=50)
    session_timeout_minutes: int = Field(default=60, ge=5, le=1440)

    # MFA
    mfa_required: bool = Field(default=False)
    mfa_totp_issuer: str = Field(default="AeroTwin AI")

    # Rate limiting
    rate_limit_per_ip: int = Field(default=100, ge=1, le=10000)
    rate_limit_per_user: int = Field(default=200, ge=1, le=10000)
    rate_limit_per_endpoint: int = Field(default=50, ge=1, le=5000)
    rate_limit_window_seconds: int = Field(default=60, ge=1, le=3600)

    # Token rotation
    rotate_refresh_on_use: bool = Field(default=True)
    blacklist_on_logout: bool = Field(default=True)
    blacklist_max_entries: int = Field(default=100000, ge=100, le=1000000)

    # CSRF
    csrf_enabled: bool = Field(default=True)
    csrf_token_bytes: int = Field(default=32, ge=16, le=64)
    csrf_cookie_name: str = Field(default="aerotwin_csrf")
    csrf_header_name: str = Field(default="X-CSRF-Token")

    # API key
    api_key_length: int = Field(default=48, ge=16, le=128)
    api_key_expire_days: int = Field(default=365, ge=1, le=3650)

    # AI security
    ai_max_prompt_length: int = Field(default=10000, ge=100, le=100000)
    ai_sensitive_patterns: list[str] = Field(
        default=["api[_-]?key", "secret", "password", "token", "credential",
                 "authorization", "bearer", "jwt", "ssn", "credit[_-]?card"]
    )

    # Monitoring
    security_log_all_events: bool = Field(default=True)
    security_alert_on_critical: bool = Field(default=True)
    security_alert_on_warning: bool = Field(default=False)


@lru_cache
def get_security_settings() -> SecuritySettings:
    """Return cached SecuritySettings singleton."""
    return SecuritySettings()
