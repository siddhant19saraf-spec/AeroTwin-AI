"""
AeroTwin AI — WebSocket Authentication

Browsers cannot set the Authorization header on WebSocket handshakes, so
clients authenticate via one of two standard mechanisms:

1. `?access_token=<jwt>` query parameter
2. `Sec-WebSocket-Protocol: access_token.<jwt>` subprotocol negotiation
   (the frontend must then echo the selected subprotocol on open)

Tokens are verified as short-lived access JWTs; the authenticated user ID
comes from the verified claims, never from client-supplied parameters.
"""

import logging

from fastapi import WebSocket

from app.auth.jwt import verify_access_token

logger = logging.getLogger(__name__)

WS_AUTH_CLOSE_CODE = 4401
WS_AUTH_FAILURE_MESSAGE = "Unauthorized: valid access token required"


def get_ws_access_token(websocket: WebSocket) -> str | None:
    """Extract the access token from the handshake (query or subprotocol)."""
    token = websocket.query_params.get("access_token")
    if token:
        return token

    protocols = websocket.headers.get("sec-websocket-protocol", "")
    for protocol in protocols.split(","):
        protocol = protocol.strip()
        if protocol.startswith("access_token."):
            return protocol[len("access_token."):]
    return None


def authenticate_websocket(websocket: WebSocket) -> dict | None:
    """Verify the WebSocket handshake and return the JWT claims.

    Returns:
        Decoded access-token claims, or None if the handshake is invalid.
    """
    token = get_ws_access_token(websocket)
    if not token:
        return None
    return verify_access_token(token)
