"""
AeroTwin AI — Google Secret Manager Resolver

Optional, out-of-process secret resolution for production deployments.
Secrets are resolved in this order:

1. Environment variables (highest priority — local/dev, CI, unit tests).
2. Google Secret Manager (when SECRET_MANAGER_ENABLED=true and the
   ``google-cloud-secretmanager`` package is installed).

Design:
- The google-cloud-secretmanager SDK is imported lazily so environments
  without the dependency (dev machines, tests) never fail.
- Resolved values are cached in-process with a TTL (default 1 hour) to
  avoid a Secret Manager round-trip per lookup.
- Failures are logged and return None so the application degrades to the
  env-var path instead of crashing at startup.

Usage::

    from app.config_secret_manager import resolve_secret

    db_url = resolve_secret("DATABASE_URL")
"""

import logging
import os
import threading
import time
from typing import Any

logger = logging.getLogger(__name__)

_CACHE_TTL_SECONDS = 3600
_cache_lock = threading.Lock()
_cache: dict[str, tuple[float, str]] = {}


def _secret_manager_enabled() -> bool:
    return os.getenv("SECRET_MANAGER_ENABLED", "false").strip().lower() == "true"


def _secret_name(env_name: str) -> str:
    """Map an env-var name to the Secret Manager secret id."""
    prefix = os.getenv("SECRET_MANAGER_PREFIX", "").strip()
    return f"{prefix}{env_name.lower()}"


def _fetch_from_secret_manager(env_name: str) -> str | None:
    """Fetch a secret payload from Google Secret Manager (blocking, cached)."""
    now = time.monotonic()
    with _cache_lock:
        cached = _cache.get(env_name)
        if cached and cached[0] + _CACHE_TTL_SECONDS > now:
            return cached[1]

    try:
        from google.cloud import secretmanager  # type: ignore
    except ImportError:
        logger.debug("google-cloud-secretmanager not installed; skipping Secret Manager")
        return None

    try:
        project_id = os.getenv("GOOGLE_CLOUD_PROJECT", "aerotwin-prod")
        secret_id = _secret_name(env_name)
        client = secretmanager.SecretManagerServiceClient()
        name = (
            f"projects/{project_id}/secrets/{secret_id}/versions/latest"
        )
        response = client.access_secret_version(request={"name": name})
        value = response.payload.data.decode("utf-8")
        with _cache_lock:
            _cache[env_name] = (now, value)
        logger.info("Resolved secret %s from Secret Manager", secret_id)
        return value
    except Exception:
        logger.exception("Failed to resolve secret '%s' from Secret Manager", env_name)
        return None


def resolve_secret(env_name: str, default: Any = None) -> str | None:
    """Resolve a secret from the environment, falling back to Secret Manager.

    Args:
        env_name: UPPER_CASE env var name (also used as the secret id base).
        default: Value returned if the secret cannot be resolved.

    Returns:
        The resolved secret value, or ``default``.
    """
    value = os.getenv(env_name)
    if value:
        return value
    if _secret_manager_enabled():
        fetched = _fetch_from_secret_manager(env_name)
        if fetched is not None:
            return fetched
    return default


def invalidate_secret_cache(env_name: str | None = None) -> None:
    """Drop cached Secret Manager values (used after a rotation)."""
    with _cache_lock:
        if env_name is None:
            _cache.clear()
        else:
            _cache.pop(env_name, None)
