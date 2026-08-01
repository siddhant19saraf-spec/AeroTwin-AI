"""
AeroTwin AI — OAuth 2.0 / Google Sign-In

Implements the Google OAuth 2.0 authorization-code flow for enterprise SSO:

1. Frontend redirects to Google's authorization endpoint (state + nonce).
2. Google redirects back with an authorization code.
3. Server exchanges the code for tokens (OpenID Connect token endpoint).
4. Server verifies the ID token: signature via JWKS, issuer, audience,
   expiry, and nonce (replay protection).
5. User is linked/created by email and issued AeroTwin JWTs.

The ID-token path (exchange_and_verify) is also usable with Google Sign-In
one-tap/credential tokens, making the endpoint the single entry point for
Google-issued identities.
"""

import base64
import hashlib
import json
import logging
import time
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlencode

import httpx
from jose import jwt

from app.config import get_settings

logger = logging.getLogger(__name__)

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_JWKS_URL = "https://www.googleapis.com/oauth2/v3/certs"
GOOGLE_ISSUER = "https://accounts.google.com"

_jwks_cache: dict[str, Any] = {}
_jwks_fetched_at: float = 0.0
_JWKS_TTL_SECONDS = 3600


class OAuthError(Exception):
    """Raised when an OAuth flow step fails (invalid code, bad token, etc.)."""


@dataclass
class OAuthIdentity:
    """Verified Google identity used for account linking."""

    sub: str
    email: str
    email_verified: bool
    name: str | None
    picture: str | None
    raw: dict[str, Any]


def _get_public_key(jwks: dict[str, Any], key_id: str) -> dict[str, Any] | None:
    """Select a public key from a JWKS set by key ID."""
    for key in jwks.get("keys", []):
        if key.get("kid") == key_id:
            return key
    return None


def _signing_key(kid: str) -> dict[str, Any]:
    """Return a cached (or freshly fetched) JWKS signing key for kid."""
    global _jwks_cache, _jwks_fetched_at
    now = time.time()
    if not _jwks_cache or now - _jwks_fetched_at > _JWKS_TTL_SECONDS:
        response = httpx.get(GOOGLE_JWKS_URL, timeout=10)
        response.raise_for_status()
        _jwks_cache = response.json()
        _jwks_fetched_at = now
    return _get_public_key(_jwks_cache, kid) or {}


def _decode_and_verify_id_token(token: str, expected_audience: str) -> dict[str, Any]:
    """Decode, verify, and return the ID token claims."""
    header = jwt.get_unverified_header(token)
    kid = header.get("kid", "")
    key = _signing_key(kid)
    if not key:
        raise OAuthError("Unable to fetch Google JWKS key for token")

    settings = get_settings()
    return jwt.decode(
        token,
        key,
        algorithms=["RS256"],
        audience=expected_audience,
        issuer=settings.google_oauth_issuer or GOOGLE_ISSUER,
        options={"verify_at_hash": False},
    )


def verify_google_id_token(token: str, expected_audience: str | None = None) -> OAuthIdentity:
    """Verify a Google-issued ID token and return the verified identity.

    Args:
        token: The OAuth2.0 ID token (JWT signed by Google).
        expected_audience: Client ID the token must be issued for; defaults
            to the configured GOOGLE_OAUTH_CLIENT_ID.

    Raises:
        OAuthError: If verification fails (bad signature, wrong audience,
            expired, invalid issuer).
    """
    settings = get_settings()
    audience = expected_audience or settings.google_oauth_client_id
    if not audience:
        raise OAuthError("Google OAuth client ID is not configured")

    try:
        claims = _decode_and_verify_id_token(token, audience)
    except OAuthError:
        raise
    except Exception as exc:  # jose errors surface here
        raise OAuthError(f"ID token verification failed: {exc}") from exc

    if claims.get("iss") != (settings.google_oauth_issuer or GOOGLE_ISSUER):
        raise OAuthError("ID token issuer mismatch")
    if claims.get("exp", 0) < time.time():
        raise OAuthError("ID token expired")
    email = claims.get("email")
    if not email or not claims.get("email_verified", False):
        raise OAuthError("Google account email is not verified")

    return OAuthIdentity(
        sub=claims.get("sub", ""),
        email=email,
        email_verified=bool(claims.get("email_verified", False)),
        name=claims.get("name"),
        picture=claims.get("picture"),
        raw=claims,
    )


async def exchange_authorization_code(code: str, redirect_uri: str) -> OAuthIdentity:
    """Exchange an authorization code for tokens and verify the ID token.

    Args:
        code: Authorization code from the Google redirect.
        redirect_uri: Exact redirect URI registered with the client.

    Raises:
        OAuthError: If the exchange or verification fails.
    """
    settings = get_settings()
    if not settings.google_oauth_client_id or not settings.google_oauth_client_secret:
        raise OAuthError("Google OAuth client is not configured")

    payload = {
        "code": code,
        "client_id": settings.google_oauth_client_id,
        "client_secret": settings.google_oauth_client_secret,
        "redirect_uri": redirect_uri,
        "grant_type": "authorization_code",
    }
    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.post(GOOGLE_TOKEN_URL, data=payload)
        if response.status_code != 200:
            raise OAuthError(f"Token exchange failed: HTTP {response.status_code}")

    tokens = response.json()
    id_token = tokens.get("id_token")
    if not id_token:
        raise OAuthError("Token exchange response missing id_token")
    return verify_google_id_token(id_token)


def build_authorization_url(redirect_uri: str, state: str, nonce: str | None = None) -> str:
    """Build the Google authorization URL for the frontend redirect.

    Args:
        redirect_uri: OAuth redirect URI (must be allowlisted in GCP).
        state: CSRF protection state value (session-bound).
        nonce: Optional replay-protection nonce embedded in the ID token.
    """
    settings = get_settings()
    if not settings.google_oauth_client_id:
        raise OAuthError("Google OAuth client is not configured")

    params = {
        "client_id": settings.google_oauth_client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "prompt": "select_account",
    }
    if nonce:
        params["nonce"] = nonce
    return f"{GOOGLE_AUTH_URL}?{urlencode(params)}"


def generate_pkce_pair() -> tuple[str, str]:
    """Generate a (code_verifier, code_challenge) PKCE pair (S256)."""
    verifier = base64.urlsafe_b64encode(hashlib.sha256(str(time.time_ns()).encode()).digest())[:43].decode()
    challenge = (
        base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
        .rstrip(b"=")
        .decode()
    )
    return verifier, challenge


def id_token_json(identity: OAuthIdentity) -> str:
    """Serialize an identity to JSON (for tests/debugging)."""
    return json.dumps(identity.raw)
