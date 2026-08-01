"""
AeroTwin AI — Authentication Middleware

Pre-authenticates requests by extracting and validating JWT tokens
from the Authorization header. Sets request.state.user_payload for
downstream use. Does NOT block unauthenticated requests — that is
handled by the auth dependencies at the route level.

Design:
- Public paths (health, docs, auth endpoints) are excluded from
  authentication processing.
- The middleware is passive: it attaches user info if available,
  but does not reject requests. Route-level Depends() handles rejection.
- This avoids duplicating exclusion path lists across middleware and routes.
"""

import re

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.auth.jwt import verify_access_token

PUBLIC_PATHS: list[re.Pattern] = [
    re.compile(r"^/api/v1/health/"),
    re.compile(r"^/api/v1/auth/"),
    re.compile(r"^/docs?"),
    re.compile(r"^/redoc?"),
    re.compile(r"^/openapi.json"),
]


class AuthenticationMiddleware(BaseHTTPMiddleware):
    """Middleware that pre-authenticates requests for downstream use."""

    async def dispatch(self, request: Request, call_next) -> Response:
        request.state.user_payload = None
        request.state.is_authenticated = False

        if not self._is_public_path(request.url.path):
            auth_header = request.headers.get("Authorization")
            if auth_header and auth_header.startswith("Bearer "):
                token = auth_header.removeprefix("Bearer ").strip()
                payload = verify_access_token(token)
                if payload is not None:
                    request.state.user_payload = payload
                    request.state.is_authenticated = True

        return await call_next(request)

    @staticmethod
    def _is_public_path(path: str) -> bool:
        """Check if the request path is publicly accessible."""
        return any(pattern.match(path) for pattern in PUBLIC_PATHS)
