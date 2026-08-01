"""
AeroTwin AI — Token Blacklist

In-memory token blacklist for revoking tokens on logout and refresh rotation.
Supports TTL-based auto-cleanup of expired entries.

Design:
- In-memory set with expiration tracking
- Auto-cleanup on check operations
- Thread-safe via asyncio.Lock
- Configurable max entries
"""

import asyncio
from datetime import UTC, datetime

from app.security.config import get_security_settings


class TokenBlacklist:
    """In-memory token blacklist with TTL-based auto-cleanup."""

    def __init__(self, max_entries: int = 100000) -> None:
        self._blacklist: dict[str, datetime] = {}
        self._lock = asyncio.Lock()
        self._max_entries = max_entries

    async def blacklist(self, jti: str, expires_at: datetime | None = None) -> None:
        """Add a token to the blacklist.

        Args:
            jti: JWT ID of the token to blacklist.
            expires_at: When the token naturally expires (for TTL cleanup).
                       None means the entry never expires.
        """
        async with self._lock:
            if len(self._blacklist) >= self._max_entries:
                self._cleanup_sync()
            self._blacklist[jti] = expires_at

    async def is_blacklisted(self, jti: str) -> bool:
        """Check if a token is blacklisted.

        Performs cleanup of expired entries before checking.

        Args:
            jti: JWT ID to check.

        Returns:
            True if the token is blacklisted.
        """
        async with self._lock:
            self._cleanup_sync()
            return jti in self._blacklist

    async def cleanup(self) -> int:
        """Remove all expired entries from the blacklist.

        Returns:
            Number of entries removed.
        """
        async with self._lock:
            return self._cleanup_sync()

    def _cleanup_sync(self) -> int:
        """Synchronous cleanup — must be called while holding the lock."""
        now = datetime.now(UTC)
        expired = [
            jti for jti, exp in self._blacklist.items()
            if exp is not None and exp <= now
        ]
        for jti in expired:
            del self._blacklist[jti]
        return len(expired)

    async def get_size(self) -> int:
        """Get the current number of blacklisted tokens."""
        async with self._lock:
            return len(self._blacklist)


_blacklist_instance: TokenBlacklist | None = None
_blacklist_lock = asyncio.Lock()


async def get_token_blacklist() -> TokenBlacklist:
    """Return the singleton TokenBlacklist instance."""
    global _blacklist_instance
    if _blacklist_instance is None:
        async with _blacklist_lock:
            if _blacklist_instance is None:
                settings = get_security_settings()
                _blacklist_instance = TokenBlacklist(
                    max_entries=settings.blacklist_max_entries
                )
    return _blacklist_instance
