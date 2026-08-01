"""
AeroTwin AI — Idempotency Store

Provides idempotency key support for POST/PATCH/PUT endpoints to prevent
duplicate processing of the same request. Uses in-memory store by default;
swap for Redis in production.
"""

import asyncio
import hashlib
import json
import time
from collections import OrderedDict
from typing import Any

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse


class IdempotencyStore:
    """In-memory idempotency key-value store with TTL."""

    def __init__(self, ttl_seconds: int = 3600, max_entries: int = 10000) -> None:
        self._store: OrderedDict[str, tuple[float, dict[str, Any]]] = OrderedDict()
        self._pending: set[str] = set()
        self._max_entries = max_entries
        self._ttl_seconds = ttl_seconds
        self._lock = asyncio.Lock()

    async def set_response(self, key: str, status_code: int, body: dict,
                            headers: dict[str, str] | None = None) -> None:
        """Store a response for an idempotency key."""
        async with self._lock:
            self._evict_expired()
            if len(self._store) >= self._max_entries:
                self._store.popitem(last=False)
            self._store[key] = (time.time(), {
                "status_code": status_code,
                "body": body,
                "headers": headers or {},
            })
            self._pending.discard(key)

    async def get_response(self, key: str) -> dict[str, Any] | None:
        """Get stored response for an idempotency key."""
        async with self._lock:
            self._evict_expired()
            if key in self._store:
                return self._store[key][1]
            return None

    async def is_pending(self, key: str) -> bool:
        """Check if a key is currently being processed."""
        async with self._lock:
            return key in self._pending

    async def mark_pending(self, key: str) -> None:
        """Mark a key as being processed."""
        async with self._lock:
            self._pending.add(key)

    async def remove(self, key: str) -> None:
        """Remove a key from the store."""
        async with self._lock:
            self._store.pop(key, None)
            self._pending.discard(key)

    async def get_size(self) -> int:
        """Get the number of stored responses."""
        async with self._lock:
            return len(self._store) + len(self._pending)

    def _evict_expired(self) -> None:
        """Remove expired entries."""
        now = time.time()
        expired = [k for k, (ts, _) in self._store.items() if now - ts > self._ttl_seconds]
        for k in expired:
            del self._store[k]


_store: IdempotencyStore | None = None


def get_idempotency_store() -> IdempotencyStore:
    """Return the singleton IdempotencyStore instance."""
    global _store
    if _store is None:
        _store = IdempotencyStore()
    return _store


class IdempotencyMiddleware(BaseHTTPMiddleware):
    """FastAPI middleware that enforces idempotency-key headers."""

    def __init__(self, app: Any) -> None:
        super().__init__(app)

    async def dispatch(self, request: Any, call_next: Any) -> Any:
        if request.method not in ("POST", "PATCH", "PUT"):
            return await call_next(request)

        idempotency_key = request.headers.get("Idempotency-Key")
        if not idempotency_key:
            return await call_next(request)

        key_hash = hashlib.sha256(idempotency_key.encode()).hexdigest()

        store = get_idempotency_store()
        if await store.is_pending(key_hash):
            return JSONResponse(
                status_code=409,
                content={"error": "CONFLICT", "message": "Request is already being processed"},
            )

        existing = await store.get_response(key_hash)
        if existing is not None:
            return JSONResponse(
                content=existing["body"],
                status_code=existing["status_code"],
                headers=existing.get("headers", {}),
            )

        await store.mark_pending(key_hash)
        try:
            response = await call_next(request)
            response_body = b""
            async for chunk in response.body_iterator:
                response_body += chunk
            body = json.loads(response_body) if response_body else {}
            await store.set_response(key_hash, response.status_code, body,
                                      dict(response.headers))
            return JSONResponse(content=body, status_code=response.status_code,
                                headers=dict(response.headers))
        except Exception:
            await store.remove(key_hash)
            raise
