"""
AeroTwin AI — Notification Celery Tasks

Background tasks for delivering notifications across multiple channels
(in-app, email, push, webhook). Handles single and batch delivery,
webhook retry logic, and scheduled digest emails.

Tasks:
- task_send_notification: Deliver a single notification
- task_send_batch_notifications: Deliver multiple notifications
- task_deliver_webhook: HTTP webhook delivery with retry
- task_send_digest: Scheduled digest email for a user
"""

import asyncio
import time
from typing import Any

import structlog

from app.workers.celery_app import celery_app

logger = structlog.get_logger(__name__)


@celery_app.task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    acks_late=True,
    queue="notifications",
)
def task_send_notification(
    self,
    notification_id: str,
    channel: str,
    title: str,
    body: str,
    user_id: str | None = None,
    email: str | None = None,
    push_token: str | None = None,
    webhook_url: str | None = None,
    priority: str = "normal",
    data: dict[str, Any] | None = None,
    correlation_id: str | None = None,
) -> dict:
    """Send a single notification through the NotificationManager.

    Args:
        notification_id: Unique identifier for this notification.
        channel: Delivery channel (in_app, email, push, webhook).
        title: Notification title.
        body: Notification body text.
        user_id: Target user ID (for in-app/email).
        email: Target email address.
        push_token: FCM push token.
        webhook_url: Webhook endpoint URL.
        priority: Message priority (normal, high, critical).
        data: Additional payload data.
        correlation_id: Correlation ID for tracing.

    Returns:
        Dict with delivery status and result details.
    """
    t0 = time.monotonic()
    logger.info(
        "Sending notification",
        notification_id=notification_id,
        channel=channel,
        title=title,
        user_id=user_id,
    )

    try:
        from app.notifications.manager import get_notification_manager
        from app.orchestration.models.enums import NotificationChannel

        manager = get_notification_manager()

        async def _send() -> dict:
            result = await manager.notify(
                channel=NotificationChannel(channel),
                title=title,
                body=body,
                user_id=user_id,
                email=email,
                push_token=push_token,
                webhook_url=webhook_url,
                priority=priority,
                data=data or {},
                correlation_id=correlation_id,
            )
            return {
                "notification_id": notification_id,
                "channel": channel,
                "status": result.status,
                "delivered_at": result.delivered_at.isoformat() if result.delivered_at else None,
                "error": result.error,
                "attempts": result.attempts,
            }

        result = asyncio.run(_send())
        elapsed = time.monotonic() - t0
        logger.info(
            "Notification sent",
            notification_id=notification_id,
            status=result["status"],
            elapsed_seconds=round(elapsed, 2),
        )
        return result

    except Exception as exc:
        logger.exception("Notification delivery failed", notification_id=notification_id)
        raise self.retry(exc=exc)


@celery_app.task(
    bind=True,
    max_retries=2,
    default_retry_delay=30,
    queue="notifications",
)
def task_send_batch_notifications(
    self,
    notifications: list[dict],
) -> list[dict]:
    """Send multiple notifications in batch.

    Args:
        notifications: List of notification payload dicts, each containing
                       channel, title, body, user_id, and optional fields.

    Returns:
        List of delivery result dicts for each notification.
    """
    t0 = time.monotonic()
    logger.info("Sending batch notifications", count=len(notifications))

    try:
        from app.notifications.manager import get_notification_manager
        from app.notifications.models import NotificationMessage
        from app.orchestration.models.enums import NotificationChannel, NotificationPriority

        manager = get_notification_manager()

        async def _send_batch() -> list[dict]:
            messages = [
                NotificationMessage(
                    channel=NotificationChannel(n.get("channel", "in_app")),
                    title=n.get("title", ""),
                    body=n.get("body", ""),
                    priority=NotificationPriority(n.get("priority", "normal")),
                    user_id=n.get("user_id"),
                    email=n.get("email"),
                    push_token=n.get("push_token"),
                    webhook_url=n.get("webhook_url"),
                    data=n.get("data", {}),
                    correlation_id=n.get("correlation_id"),
                )
                for n in notifications
            ]
            results = await manager.send_batch(messages)
            return [
                {
                    "channel": r.channel.value if hasattr(r.channel, "value") else str(r.channel),
                    "status": r.status,
                    "delivered_at": r.delivered_at.isoformat() if r.delivered_at else None,
                    "error": r.error,
                    "attempts": r.attempts,
                }
                for r in results
            ]

        results = asyncio.run(_send_batch())
        elapsed = time.monotonic() - t0
        logger.info(
            "Batch notifications sent",
            total=len(results),
            elapsed_seconds=round(elapsed, 2),
        )
        return results

    except Exception as exc:
        logger.exception("Batch notification failed")
        raise self.retry(exc=exc)


@celery_app.task(
    bind=True,
    max_retries=5,
    default_retry_delay=30,
    queue="notifications",
)
def task_deliver_webhook(
    self,
    webhook_url: str,
    payload: dict,
    retry_count: int = 0,
) -> dict:
    """Deliver a webhook payload to an external endpoint with retry.

    Args:
        webhook_url: The target webhook URL.
        payload: JSON-serializable payload to deliver.
        retry_count: Current retry attempt number.

    Returns:
        Dict with delivery status and HTTP response details.
    """
    t0 = time.monotonic()
    logger.info("Delivering webhook", url=webhook_url, retry=retry_count)

    try:
        import httpx

        async def _deliver() -> dict:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    webhook_url,
                    json=payload,
                    headers={"Content-Type": "application/json"},
                )
                response.raise_for_status()
                return {
                    "url": webhook_url,
                    "status_code": response.status_code,
                    "body": response.text[:1000],
                    "success": True,
                }

        result = asyncio.run(_deliver())
        elapsed = time.monotonic() - t0
        logger.info(
            "Webhook delivered",
            url=webhook_url,
            status_code=result["status_code"],
            elapsed_seconds=round(elapsed, 2),
        )
        return result

    except Exception as exc:
        logger.warning("Webhook delivery failed", url=webhook_url, error=str(exc))
        if retry_count < 5:
            countdown = min(2 ** retry_count * 30, 3600)
            raise self.retry(exc=exc, countdown=countdown)
        return {
            "url": webhook_url,
            "success": False,
            "error": str(exc),
            "max_retries_exceeded": True,
        }


@celery_app.task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    queue="notifications",
)
def task_send_digest(
    self,
    user_id: str,
    frequency: str,
) -> dict:
    """Generate and send a digest email for a user.

    Args:
        user_id: Target user identifier.
        frequency: Digest frequency (daily, weekly, monthly).

    Returns:
        Dict with digest delivery status.
    """
    t0 = time.monotonic()
    logger.info("Sending digest", user_id=user_id, frequency=frequency)

    try:
        from app.notifications.manager import get_notification_manager
        from app.orchestration.models.enums import NotificationChannel

        manager = get_notification_manager()

        async def _send_digest() -> dict:
            result = await manager.notify(
                channel=NotificationChannel.EMAIL,
                title=f"AeroTwin {frequency.title()} Digest",
                body=f"Your {frequency} digest of AeroTwin activities.",
                user_id=user_id,
                data={"digest_frequency": frequency, "generated_at": str(t0)},
            )
            return {
                "user_id": user_id,
                "frequency": frequency,
                "status": result.status,
                "delivered_at": result.delivered_at.isoformat() if result.delivered_at else None,
            }

        result = asyncio.run(_send_digest())
        elapsed = time.monotonic() - t0
        logger.info(
            "Digest sent",
            user_id=user_id,
            frequency=frequency,
            elapsed_seconds=round(elapsed, 2),
        )
        return result

    except Exception as exc:
        logger.exception("Digest send failed", user_id=user_id)
        raise self.retry(exc=exc)
