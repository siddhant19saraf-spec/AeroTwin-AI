"""
AeroTwin AI — API Key Authentication

Provides API key generation, validation, and management for service-to-service
and programmatic access. API keys are hashed (SHA-256) before storage and
only the prefix is exposed for identification.
"""

import asyncio
import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

from app.security.config import get_security_settings
from app.security.models import APIKey

KEY_PREFIX = "at_"


class APIKeyManager:
    """API key generation and validation manager."""

    def __init__(self) -> None:
        self._keys: dict[str, APIKey] = {}
        self._lock = asyncio.Lock()

    async def create_key(self, name: str, role: str = "viewer",
                          permissions: list[str] | None = None,
                          created_by: str | None = None,
                          expire_days: int | None = None,
                          expires_at: datetime | None = None) -> dict[str, Any]:
        """Generate a new API key.

        Args:
            name: Human-readable name for the key.
            role: RBAC role for the key.
            permissions: Granular permissions.
            created_by: User ID who created the key.
            expire_days: Days until key expiration.
            expires_at: Exact expiration datetime.

        Returns:
            Dict with key, name, role, key_id, etc.
        """
        settings = get_security_settings()
        raw_key = KEY_PREFIX + secrets.token_urlsafe(settings.api_key_length)
        key_hash = hashlib.sha256(raw_key.encode()).hexdigest()
        key_prefix = KEY_PREFIX

        if expire_days and not expires_at:
            expires_at = datetime.now(UTC) + timedelta(days=expire_days)
        elif settings.api_key_expire_days and not expires_at:
            expires_at = datetime.now(UTC) + timedelta(days=settings.api_key_expire_days)

        api_key = APIKey(
            key_hash=key_hash,
            key_prefix=key_prefix,
            name=name,
            role=role,
            permissions=permissions or [],
            created_by=created_by,
            expires_at=expires_at,
        )

        async with self._lock:
            self._keys[api_key.id] = api_key

        return {
            "key": raw_key,
            "key_id": api_key.id,
            "name": name,
            "role": role,
            "permissions": permissions or [],
            "created_by": created_by or "",
            "created_at": api_key.created_at.isoformat(),
            "expires_at": expires_at.isoformat() if expires_at else None,
        }

    async def validate_key(self, raw_key: str) -> APIKey | None:
        """Validate a raw API key and return the associated APIKey record."""
        key_hash = hashlib.sha256(raw_key.encode()).hexdigest()
        async with self._lock:
            for api_key in self._keys.values():
                if api_key.key_hash == key_hash:
                    if not api_key.is_active:
                        return None
                    if api_key.expires_at and api_key.expires_at < datetime.now(UTC):
                        return None
                    api_key.last_used_at = datetime.now(UTC)
                    return api_key
        return None

    async def revoke_key(self, key_id: str) -> bool:
        """Revoke an API key by ID."""
        async with self._lock:
            if key_id in self._keys:
                self._keys[key_id].is_active = False
                return True
            return False

    async def get_key(self, key_id: str) -> APIKey | None:
        """Get an API key record by ID (without exposing the raw key)."""
        async with self._lock:
            return self._keys.get(key_id)

    async def list_keys(self) -> list[APIKey]:
        """List all API key records."""
        async with self._lock:
            return list(self._keys.values())


_api_key_manager: APIKeyManager | None = None


def get_api_key_manager() -> APIKeyManager:
    """Return the singleton APIKeyManager instance."""
    global _api_key_manager
    if _api_key_manager is None:
        _api_key_manager = APIKeyManager()
    return _api_key_manager
