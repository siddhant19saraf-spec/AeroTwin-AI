"""Context store — shared memory for inter-agent communication.

Agents publish outputs to the context store under namespaced keys
(e.g. 'workflow:{id}:inspection_result'). Other agents and the
orchestrator can read them, enabling cross-agent collaboration
without tight coupling.
"""

import time
from datetime import UTC, datetime
from typing import Any


class ContextStore:
    """In-process shared memory with TTL-based expiry and namespacing."""

    def __init__(self, default_ttl_seconds: int = 3600) -> None:
        self._data: dict[str, dict[str, Any]] = {}
        self._expiry: dict[str, float] = {}
        self._default_ttl = default_ttl_seconds

    def set(
        self,
        key: str,
        value: Any,
        ttl_seconds: int | None = None,
        workflow_id: str | None = None,
    ) -> None:
        """Store a value under a key with optional TTL."""
        full_key = f"workflow:{workflow_id}:{key}" if workflow_id else key
        self._data[full_key] = {
            "value": value,
            "updated_at": datetime.now(UTC).isoformat(),
            "writer": None,
        }
        self._expiry[full_key] = time.time() + (ttl_seconds or self._default_ttl)

    def get(self, key: str, workflow_id: str | None = None, default: Any = None) -> Any:
        """Retrieve a value by key, respecting TTL expiry."""
        full_key = f"workflow:{workflow_id}:{key}" if workflow_id else key
        if full_key not in self._data:
            return default
        if time.time() > self._expiry.get(full_key, time.time()):
            del self._data[full_key]
            return default
        return self._data[full_key]["value"]

    def get_with_metadata(self, key: str, workflow_id: str | None = None) -> dict | None:
        """Retrieve a value with its metadata (updated_at, writer)."""
        full_key = f"workflow:{workflow_id}:{key}" if workflow_id else key
        if full_key not in self._data:
            return None
        if time.time() > self._expiry.get(full_key, time.time()):
            del self._data[full_key]
            return None
        return self._data[full_key]

    def delete(self, key: str, workflow_id: str | None = None) -> bool:
        """Remove a key from the store."""
        full_key = f"workflow:{workflow_id}:{key}" if workflow_id else key
        if full_key in self._data:
            del self._data[full_key]
            del self._expiry[full_key]
            return True
        return False

    def keys(self, prefix: str | None = None, workflow_id: str | None = None) -> list[str]:
        """List keys, optionally filtered by prefix."""
        base = f"workflow:{workflow_id}:" if workflow_id else ""
        return [
            k for k in self._data
            if (not base or k.startswith(base)) and (not prefix or k.endswith(prefix) or prefix in k)
        ]

    def workflow_snapshot(self, workflow_id: str) -> dict:
        """Return all context values for a workflow as a dict."""
        prefix = f"workflow:{workflow_id}:"
        return {
            k[len(prefix):]: v["value"]
            for k, v in self._data.items()
            if k.startswith(prefix) and time.time() <= self._expiry.get(k, 0)
        }

    def clear_workflow(self, workflow_id: str) -> int:
        """Remove all context for a workflow. Returns number of keys removed."""
        prefix = f"workflow:{workflow_id}:"
        removed = [k for k in self._data if k.startswith(prefix)]
        for k in removed:
            del self._data[k]
            del self._expiry[k]
        return len(removed)

    def clear(self) -> None:
        self._data.clear()
        self._expiry.clear()

    def stats(self) -> dict:
        return {
            "total_keys": len(self._data),
            "active_workflows": len({k.split(":")[1] for k in self._data if k.startswith("workflow:")}),
        }


_context_store: ContextStore | None = None


def get_context_store() -> ContextStore:
    """Return the process-wide singleton context store."""
    global _context_store
    if _context_store is None:
        _context_store = ContextStore()
    return _context_store
