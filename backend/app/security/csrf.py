"""
AeroTwin AI — CSRF Middleware

Provides Cross-Site Request Forgery protection using the Double Submit Cookie
pattern. A cryptographically random token is set as a cookie and must be
included in a custom header for state-changing requests.
"""

import secrets
from typing import Any

from starlette.middleware.base import BaseHTTPMiddleware

from app.exceptions import ForbiddenException
from app.security.config import get_security_settings

CSRF_COOKIE_NAME = "aerotwin_csrf"
CSRF_HEADER_NAME = "X-XSRF-TOKEN"


def generate_csrf_token() -> str:
    """Generate a cryptographically random CSRF token (hex string)."""
    settings = get_security_settings()
    return secrets.token_hex(settings.csrf_token_bytes)


class CSRFMiddleware(BaseHTTPMiddleware):
    """FastAPI middleware that enforces CSRF protection."""

    SAFE_METHODS = {"GET", "HEAD", "OPTIONS", "TRACE"}

    def __init__(self, app: Any) -> None:
        super().__init__(app)
        self._cookie_name = CSRF_COOKIE_NAME
        self._header_name = CSRF_HEADER_NAME
        self._enabled = get_security_settings().csrf_enabled

    async def dispatch(self, request: Any, call_next: Any) -> Any:
        if not self._enabled or request.method in self.SAFE_METHODS:
            response = await call_next(request)
            if not request.cookies.get(self._cookie_name):
                token = generate_csrf_token()
                response.set_cookie(
                    key=self._cookie_name,
                    value=token,
                    secure=True,
                    httponly=True,
                    samesite="strict",
                )
            return response

        cookie_token = request.cookies.get(self._cookie_name)
        header_token = request.headers.get(self._header_name)

        if not cookie_token or not header_token:
            raise ForbiddenException("CSRF token missing")

        if not secrets.compare_digest(cookie_token, header_token):
            raise ForbiddenException("CSRF token mismatch")

        return await call_next(request)
