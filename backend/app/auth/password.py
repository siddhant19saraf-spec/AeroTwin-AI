"""
AeroTwin AI — Password Management

Provides password hashing and verification using Argon2 (primary) and
bcrypt (fallback) via passlib. Follows NIST SP 800-63B password guidelines
for enterprise security.

Design decisions:
- Argon2 is the primary algorithm (memory-hard, resistant to GPU/ASIC).
- bcrypt is kept as fallback for legacy hash migration.
- passlib abstracts the algorithm — scheme changes don't affect callers.
- Argon2 parameters are configurable via SecuritySettings.
- Never log passwords or password hashes.
"""

from passlib.context import CryptContext

from app.security.config import get_security_settings

_sec_settings = get_security_settings()

_password_context = CryptContext(
    schemes=["argon2", "bcrypt"],
    deprecated="auto",
    argon2__time_cost=_sec_settings.argon2_time_cost,
    argon2__memory_cost=_sec_settings.argon2_memory_cost,
    argon2__parallelism=_sec_settings.argon2_parallelism,
    bcrypt__rounds=12,
)


def hash_password(password: str) -> str:
    """Hash a plain-text password using bcrypt.

    Args:
        password: Plain-text password (must meet complexity requirements).

    Returns:
        bcrypt hash string suitable for storage.

    Raises:
        ValueError: If password is empty or exceeds maximum length.
    """
    _validate_password_policy(password)
    return _password_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain-text password against its bcrypt hash.

    Uses constant-time comparison to prevent timing attacks.

    Args:
        plain_password: Plain-text password to verify.
        hashed_password: bcrypt hash to verify against.

    Returns:
        True if the password matches the hash, False otherwise.
    """
    return _password_context.verify(plain_password, hashed_password)


def _validate_password_policy(password: str) -> None:
    """Validate password against enterprise security policy.

    NIST SP 800-63B recommends:
    - Minimum 8 characters (12 for enterprise).
    - Maximum 128 characters (prevents hash DoS).
    - No composition rules (we check length only — complexity is
      enforced by password managers and breach detection).

    Args:
        password: Password to validate.

    Raises:
        ValueError: If password fails policy requirements.
    """
    if not password:
        raise ValueError("Password cannot be empty")

    if len(password) < 12:
        raise ValueError("Password must be at least 12 characters long")

    if len(password) > 128:
        raise ValueError("Password cannot exceed 128 characters")
