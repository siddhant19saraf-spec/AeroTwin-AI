"""
AeroTwin AI — Sensitive Field Encryption

Fernet (AES-128-CBC + HMAC-SHA256) encryption for sensitive fields at rest
(e.g. API keys, push tokens, webhook URLs, credentials). Values are stored
as fernet tokens prefixed with ``enc:`` so encrypted and plaintext fields
are distinguishable and migration is safe.

Key management:
- FIELD_ENCRYPTION_KEY holds a urlsafe base64 32-byte key (see
  infrastructure/scripts/rotate-secrets.sh for rotation).
- FIELD_ENCRYPTION_PREVIOUS_KEYS (comma-separated) may hold legacy keys
  used only for decryption during rotation, so existing ciphertext remains
  readable until it is re-encrypted with the active key.
- Deriving a key from JWT_SECRET_KEY when FIELD_ENCRYPTION_KEY is unset
  keeps local/dev environments functional without a dedicated key.
"""

import base64
import hashlib
import logging
from typing import Any

from cryptography.fernet import Fernet, InvalidToken

from app.config import get_settings

logger = logging.getLogger(__name__)

PREFIX = "enc:"


def _load_keys() -> list[bytes]:
    """Return the active key first, followed by any legacy rotation keys."""
    settings = get_settings()
    keys: list[bytes] = []
    raw = settings.field_encryption_key
    if raw:
        keys.append(raw.encode("utf-8"))
    else:
        derived = hashlib.sha256(settings.jwt_secret_key.encode("utf-8")).digest()
        keys.append(base64.urlsafe_b64encode(derived))
    for legacy in settings.field_encryption_previous_keys.split(","):
        legacy = legacy.strip()
        if legacy and legacy not in keys:
            keys.append(legacy.encode("utf-8"))
    return keys


class FieldEncryptionError(Exception):
    """Raised when an encryption/decryption operation fails."""


class FieldEncryptionService:
    """Encrypt/decrypt sensitive string fields using Fernet.

    The first key is used for encryption; all keys (active + legacy) are
    tried during decryption so data encrypted before a key rotation keeps
    working until it is re-encrypted with the active key.
    """

    def __init__(self, key: bytes | None = None,
                 keys: list[bytes] | None = None) -> None:
        source = keys if keys is not None else ([key] if key is not None else _load_keys())
        self._fernets = [Fernet(k) for k in source]
        self._active = self._fernets[0]

    def encrypt(self, value: str | None) -> str | None:
        """Encrypt a plaintext string; returns ``enc:<token>`` or None."""
        if value is None or value == "":
            return value
        if value.startswith(PREFIX):
            return value
        token = self._active.encrypt(value.encode("utf-8"))
        return f"{PREFIX}{token.decode('utf-8')}"

    def decrypt(self, value: str | None) -> str | None:
        """Decrypt an ``enc:<token>`` value; passthrough for plaintext/None."""
        if value is None or value == "":
            return value
        if not value.startswith(PREFIX):
            return value
        token = value[len(PREFIX):].encode("utf-8")
        for fernet in self._fernets:
            try:
                return fernet.decrypt(token).decode("utf-8")
            except InvalidToken:
                continue
        raise FieldEncryptionError("Unable to decrypt field: invalid token")

    def encrypt_json(self, data: dict[str, Any], sensitive_keys: list[str]) -> dict[str, Any]:
        """Encrypt specific keys inside a dict, returning a new dict."""
        return {
            key: self.encrypt(str(val)) if key in sensitive_keys and val is not None else val
            for key, val in data.items()
        }

    def decrypt_json(self, data: dict[str, Any], sensitive_keys: list[str]) -> dict[str, Any]:
        """Decrypt specific keys inside a dict."""
        return {
            key: self.decrypt(val) if key in sensitive_keys and isinstance(val, str) else val
            for key, val in data.items()
        }


_service: FieldEncryptionService | None = None


def get_field_encryption_service() -> FieldEncryptionService:
    """Return the singleton field encryption service."""
    global _service
    if _service is None:
        _service = FieldEncryptionService()
    return _service


def encrypt_field(value: str | None) -> str | None:
    """Convenience wrapper for encrypting a single field."""
    return get_field_encryption_service().encrypt(value)


def decrypt_field(value: str | None) -> str | None:
    """Convenience wrapper for decrypting a single field."""
    return get_field_encryption_service().decrypt(value)
