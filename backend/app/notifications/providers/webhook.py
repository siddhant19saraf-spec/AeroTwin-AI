"""
AeroTwin AI — Webhook Notification Provider

Delivers notifications to external webhook endpoints via HTTP POST.
Supports retry logic and signature verification.
"""

import asyncio
import hashlib
import hmac
import json
import logging
from datetime import UTC, datetime

import httpx

from app.notifications.models import NotificationMessage
from app.notifications.providers.base import NotificationProvider

logger = logging.getLogger(__name__)


class WebhookProvider(NotificationProvider):
    def __init__(self, webhook_secret: str | None = None):
        self._webhook_secret = webhook_secret

    @property
    def name(self) -> str:
        return "webhook"

    async def validate(self, message: NotificationMessage) -> bool:
        return bool(message.webhook_url)

    async def send(self, message: NotificationMessage) -> dict:
        url = message.webhook_url
        payload = {
            "id": message.id,
            "title": message.title,
            "body": message.body,
            "priority": message.priority.value if message.priority else "normal",
            "data": message.data,
            "channel": message.channel.value,
            "workflow_id": message.workflow_id,
            "correlation_id": message.correlation_id,
            "timestamp": datetime.now(UTC).isoformat(),
        }

        headers = {"Content-Type": "application/json"}
        if self._webhook_secret:
            body_bytes = json.dumps(payload, separators=(",", ":")).encode()
            signature = hmac.new(
                self._webhook_secret.encode(),
                body_bytes,
                hashlib.sha256,
            ).hexdigest()
            headers["X-Signature-256"] = f"sha256={signature}"

        max_retries = 3
        last_error = None

        for attempt in range(1, max_retries + 1):
            try:
                async with httpx.AsyncClient(timeout=30.0) as client:
                    response = await client.post(url, json=payload, headers=headers)
                if response.is_success:
                    logger.info("Webhook delivered to %s: %s", url, response.status_code)
                    return {
                        "status": "delivered",
                        "provider": self.name,
                        "notification_id": message.id,
                        "status_code": response.status_code,
                        "attempts": attempt,
                    }
                else:
                    last_error = f"HTTP {response.status_code}: {response.text[:200]}"
                    logger.warning(
                        "Webhook attempt %d/%d failed for %s: %s",
                        attempt, max_retries, url, last_error,
                    )
            except httpx.TimeoutException:
                last_error = "timeout"
                logger.warning(
                    "Webhook attempt %d/%d timed out for %s",
                    attempt, max_retries, url,
                )
            except Exception as exc:
                last_error = str(exc)
                logger.warning(
                    "Webhook attempt %d/%d error for %s: %s",
                    attempt, max_retries, url, exc,
                )

            if attempt < max_retries:
                delay = 2 ** attempt
                await asyncio.sleep(delay)

        return {
            "status": "failed",
            "provider": self.name,
            "notification_id": message.id,
            "error": last_error,
            "attempts": max_retries,
        }
