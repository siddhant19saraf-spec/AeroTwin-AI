"""
AeroTwin AI — Security Headers Middleware

Applies OWASP-recommended response security headers to every response:
- Strict-Transport-Security (HSTS)
- Content-Security-Policy
- X-Frame-Options (clickjacking)
- X-Content-Type-Options (MIME sniffing)
- Referrer-Policy (information leakage)
- Permissions-Policy (browser feature restrictions)

Headers are configurable via SecuritySettings for environments where
inline styles or third-party domains require relaxed policies.
"""

import logging
from typing import Any

from starlette.types import ASGIApp, Receive, Scope, Send

logger = logging.getLogger(__name__)


class SecurityHeadersMiddleware:
    """Starlette middleware that injects security headers into responses."""

    def __init__(
        self,
        app: ASGIApp,
        *,
        hsts_max_age: int = 31536000,
        hsts_include_subdomains: bool = True,
        hsts_preload: bool = True,
        content_security_policy: str | None = None,
        x_frame_options: str = "DENY",
        referrer_policy: str = "strict-origin-when-cross-origin",
        permissions_policy: str = (
            "camera=(), microphone=(), geolocation=(), "
            "payment=(), usb=(), magnetometer=(), gyroscope=()"
        ),
        x_content_type_options: str = "nosniff",
    ) -> None:
        self.app = app
        self._headers: dict[str, str] = {
            "Strict-Transport-Security": (
                f"max-age={hsts_max_age}"
                + ("; includeSubDomains" if hsts_include_subdomains else "")
                + ("; preload" if hsts_preload else "")
            ),
            "X-Content-Type-Options": x_content_type_options,
            "X-Frame-Options": x_frame_options,
            "Referrer-Policy": referrer_policy,
            "Permissions-Policy": permissions_policy,
        }
        if content_security_policy:
            self._headers["Content-Security-Policy"] = content_security_policy

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_wrapper(message: dict[str, Any]) -> None:
            if message["type"] == "http.response.start":
                headers = message.setdefault("headers", [])
                existing = {k.lower(): v for k, v in headers}
                for name, value in self._headers.items():
                    if name.lower() not in existing:
                        headers.append((name.encode("latin-1"), value.encode("latin-1")))
            await send(message)

        await self.app(scope, receive, send_wrapper)


DEFAULT_CSP = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data: blob: https://storage.googleapis.com; "
    "connect-src 'self' wss: https://api.aerotwin.ai; "
    "frame-ancestors 'none'; "
    "base-uri 'self'; "
    "form-action 'self'; "
    "object-src 'none'"
)
