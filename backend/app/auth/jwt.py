"""
AeroTwin AI — JWT Token Management

Provides create, verify, decode, and refresh operations for JWT tokens.
Supports both access tokens (short-lived) and refresh tokens (long-lived).
Uses RS256 in production (asymmetric) and HS256 in development (symmetric).

Design decisions:
- Access tokens: 15-minute TTL, stored in browser memory (never localStorage).
- Refresh tokens: 30-day TTL, stored in httpOnly cookie (XSS-proof).
- Claims include: sub (user UUID), role, permissions, type, iss, iat, exp, jti.
- Token type claim prevents refresh tokens from being used as access tokens.
- jti (JWT ID) enables token blacklisting and refresh rotation.
- token_family links refresh tokens in a rotation chain.
"""

import uuid
from datetime import UTC, datetime, timedelta

from jose import JWTError, jwt

from app.config import get_settings

settings = get_settings()


def create_access_token(
    subject: str,
    role: str = "viewer",
    permissions: list[str] | None = None,
    jti: str | None = None,
    token_family: str | None = None,
) -> str:
    """Create a short-lived JWT access token.

    Args:
        subject: User identifier (UUID string).
        role: User role for RBAC.
        permissions: Optional list of granular permissions.
        jti: Optional JWT ID for blacklisting (auto-generated if not provided).
        token_family: Optional family ID for refresh token rotation.

    Returns:
        Encoded JWT access token string.
    """
    now = datetime.now(UTC)
    payload = {
        "sub": subject,
        "role": role,
        "permissions": permissions or [],
        "type": "access",
        "iss": settings.jwt_issuer,
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
        "jti": jti or str(uuid.uuid4()),
    }
    if token_family:
        payload["token_family"] = token_family
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def create_refresh_token(
    subject: str,
    jti: str | None = None,
    token_family: str | None = None,
) -> str:
    """Create a long-lived JWT refresh token.

    Args:
        subject: User identifier (UUID string).
        jti: Optional JWT ID for blacklisting (auto-generated if not provided).
        token_family: Optional family ID for rotation (same family = can rotate).

    Returns:
        Encoded JWT refresh token string.
    """
    now = datetime.now(UTC)
    payload = {
        "sub": subject,
        "type": "refresh",
        "iss": settings.jwt_issuer,
        "iat": now,
        "exp": now + timedelta(days=settings.refresh_token_expire_days),
        "jti": jti or str(uuid.uuid4()),
    }
    if token_family:
        payload["token_family"] = token_family
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def create_email_verification_token(email: str) -> str:
    """Create a short-lived email verification token.

    Args:
        email: Email address to verify.

    Returns:
        Encoded JWT token string (24h TTL).
    """
    now = datetime.now(UTC)
    payload = {
        "sub": email,
        "type": "email_verification",
        "iss": settings.jwt_issuer,
        "iat": now,
        "exp": now + timedelta(hours=24),
        "jti": str(uuid.uuid4()),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def create_password_reset_token(user_id: str) -> str:
    """Create a short-lived password reset token.

    Args:
        user_id: User identifier (UUID string).

    Returns:
        Encoded JWT token string (1h TTL).
    """
    now = datetime.now(UTC)
    payload = {
        "sub": user_id,
        "type": "password_reset",
        "iss": settings.jwt_issuer,
        "iat": now,
        "exp": now + timedelta(hours=1),
        "jti": str(uuid.uuid4()),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def create_mfa_setup_token(user_id: str) -> str:
    """Create a short-lived MFA setup token.

    Args:
        user_id: User identifier (UUID string).

    Returns:
        Encoded JWT token string (5min TTL).
    """
    now = datetime.now(UTC)
    payload = {
        "sub": user_id,
        "type": "mfa_setup",
        "iss": settings.jwt_issuer,
        "iat": now,
        "exp": now + timedelta(minutes=5),
        "jti": str(uuid.uuid4()),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> dict | None:
    """Decode and verify a JWT token.

    Validates signature, expiration, and issuer. Returns the payload
    on success or None if the token is invalid for any reason.

    Args:
        token: JWT token string to decode.

    Returns:
        Decoded payload dictionary or None.
    """
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
            options={
                "verify_signature": True,
                "verify_exp": True,
                "verify_iat": True,
            },
        )
        if payload.get("iss") != settings.jwt_issuer:
            return None
        return payload
    except JWTError:
        return None


def verify_access_token(token: str) -> dict | None:
    """Verify that a token is a valid, non-expired access token.

    Args:
        token: JWT token string.

    Returns:
        Decoded payload if valid, None otherwise.
    """
    payload = decode_token(token)
    if payload is None:
        return None
    if payload.get("type") != "access":
        return None
    return payload


def verify_refresh_token(token: str) -> dict | None:
    """Verify that a token is a valid refresh token.

    Args:
        token: JWT refresh token string.

    Returns:
        Decoded payload if valid, None otherwise.
    """
    payload = decode_token(token)
    if payload is None:
        return None
    if payload.get("type") != "refresh":
        return None
    return payload


def verify_token_type(token: str, expected_type: str) -> dict | None:
    """Verify a token is of a specific type (e.g. email_verification, password_reset).

    Args:
        token: JWT token string.
        expected_type: Expected token type.

    Returns:
        Decoded payload if valid and correct type, None otherwise.
    """
    payload = decode_token(token)
    if payload is None:
        return None
    if payload.get("type") != expected_type:
        return None
    return payload


def get_jti_from_token(token: str) -> str | None:
    """Extract the JWT ID (jti) from a token without full verification.

    Args:
        token: JWT token string.

    Returns:
        JTI string or None if not found.
    """
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
            options={"verify_exp": False, "verify_signature": True},
        )
        return payload.get("jti")
    except JWTError:
        return None


def get_token_expires_at(payload: dict) -> datetime | None:
    """Extract expiration datetime from a decoded token payload.

    Args:
        payload: Decoded JWT payload dictionary.

    Returns:
        Datetime of token expiration or None if not present.
    """
    exp = payload.get("exp")
    if exp is not None:
        return datetime.fromtimestamp(exp, tz=UTC)
    return None
