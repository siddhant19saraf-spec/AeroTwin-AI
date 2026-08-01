"""
AeroTwin AI — Rate Limiter

In-memory sliding window rate limiter for per-IP, per-user, and per-endpoint
throttling. Designed for single-instance deployments; replace with Redis
for multi-instance production deployments.
"""

import asyncio
import time
from collections import defaultdict
from typing import Any

from starlette.middleware.base import BaseHTTPMiddleware

from app.exceptions import RateLimitException
from app.security.config import get_security_settings


class RateLimiter:
    """In-memory sliding window rate limiter."""

    def __init__(self) -> None:
        self._windows: dict[str, list[float]] = defaultdict(list)
        self._lock = asyncio.Lock()

    async def check_rate_limit(self, key: str, limit: int = 100,
                                 window_seconds: int = 60) -> tuple[bool, dict[str, str]]:
        """Check rate limit for a key. Returns (allowed, headers)."""
        now = time.time()
        cutoff = now - window_seconds

        async with self._lock:
            window = self._windows[key]
            while window and window[0] < cutoff:
                window.pop(0)

            remaining = max(0, limit - len(window))
            reset_time = int(cutoff + window_seconds)

            if len(window) >= limit:
                headers = {
                    "X-RateLimit-Limit": str(limit),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(reset_time),
                    "Retry-After": str(int(window[0] - now + 1)),
                }
                return False, headers

            window.append(now)
            headers = {
                "X-RateLimit-Limit": str(limit),
                "X-RateLimit-Remaining": str(remaining - 1),
                "X-RateLimit-Reset": str(reset_time),
            }
            return True, headers

    async def check_ip(self, ip: str) -> bool:
        """Check if an IP address has exceeded its rate limit."""
        settings = get_security_settings()
        allowed, _ = await self.check_rate_limit(f"ip:{ip}", settings.rate_limit_per_ip,
                                                   settings.rate_limit_window_seconds)
        return allowed

    async def check_user(self, user_id: str) -> bool:
        """Check if a user has exceeded their rate limit."""
        settings = get_security_settings()
        allowed, _ = await self.check_rate_limit(f"user:{user_id}", settings.rate_limit_per_user,
                                                   settings.rate_limit_window_seconds)
        return allowed

    async def check_endpoint(self, endpoint: str, ip: str) -> bool:
        """Check if an endpoint has been hit too many times by an IP."""
        settings = get_security_settings()
        allowed, _ = await self.check_rate_limit(f"ep:{endpoint}:{ip}",
                                                   settings.rate_limit_per_endpoint,
                                                   settings.rate_limit_window_seconds)
        return allowed

    async def get_remaining(self, key: str, limit: int = 100,
                             window_seconds: int = 60) -> int:
        """Get remaining requests for a key."""
        now = time.time()
        cutoff = now - window_seconds

        async with self._lock:
            window = self._windows[key]
            while window and window[0] < cutoff:
                window.pop(0)
            return max(0, limit - len(window))

    async def cleanup_expired(self, window_seconds: int = 60) -> int:
        """Remove expired entries from all windows."""
        now = time.time()
        cutoff = now - window_seconds
        removed = 0

        async with self._lock:
            for key in list(self._windows.keys()):
                window = self._windows[key]
                before = len(window)
                while window and window[0] < cutoff:
                    window.pop(0)
                removed += before - len(window)
                if not window:
                    del self._windows[key]

        return removed

    async def raise_if_exceeded(self, key: str, max_requests: int,
                                 window_seconds: int) -> None:
        """Check rate limit and raise if exceeded."""
        allowed, _ = await self.check_rate_limit(key, max_requests, window_seconds)
        if not allowed:
            raise RateLimitException()

    async def get_stats(self) -> dict[str, Any]:
        """Get rate limiter statistics."""
        async with self._lock:
            total_entries = sum(len(w) for w in self._windows.values())
            return {
                "tracked_keys": len(self._windows),
                "total_entries": total_entries,
            }

    @staticmethod
    def get_client_key(request: Any) -> str:
        """Generate a rate limit key from a request's client IP."""
        client = getattr(request, "client", None)
        host = getattr(client, "host", "unknown") if client else "unknown"
        return f"ip:{host}"

    @staticmethod
    def get_user_key(user_id: str) -> str:
        """Generate a rate limit key for a user."""
        return f"user:{user_id}"

    @staticmethod
    def get_endpoint_key(method: str, path: str) -> str:
        """Generate a rate limit key for an endpoint."""
        return f"endpoint:{method}:{path}"


_rate_limiter: RateLimiter | None = None


def get_rate_limiter() -> RateLimiter:
    """Return the singleton RateLimiter instance."""
    global _rate_limiter
    if _rate_limiter is None:
        _rate_limiter = RateLimiter()
    return _rate_limiter


class RateLimitMiddleware(BaseHTTPMiddleware):
    """FastAPI middleware for rate limiting requests."""

    def __init__(self, app: Any) -> None:
        super().__init__(app)

    async def dispatch(self, request: Any, call_next: Any) -> Any:
        key = RateLimiter.get_client_key(request)
        limiter = get_rate_limiter()
        allowed, headers = await limiter.check_rate_limit(key)
        if not allowed:
            from fastapi.responses import JSONResponse
            return JSONResponse(
                status_code=429,
                content={"error": "RATE_LIMITED", "message": "Too many requests"},
                headers=headers,
            )
        response = await call_next(request)
        for header_name, header_value in headers.items():
            response.headers[header_name] = header_value
        return response
