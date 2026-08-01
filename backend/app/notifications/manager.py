"""
AeroTwin AI — Notification Manager

Central notification dispatch system that routes messages to appropriate
providers based on channel, handles delivery retries, and integrates
with the event bus for async delivery.

Design:
- Provider registry pattern for extensibility
- Automatic provider selection based on NotificationChannel
- Delivery retry with exponential backoff
- Event bus integration for async dispatch
- Delivery result tracking
- Batch notification support
"""

import asyncio
import logging
from datetime import UTC, datetime
from typing import Any

from app.notifications.models import DeliveryResult, NotificationMessage
from app.notifications.providers.base import NotificationProvider
from app.notifications.providers.email import EmailProvider
from app.notifications.providers.in_app import InAppProvider
from app.notifications.providers.push import PushProvider
from app.notifications.providers.webhook import WebhookProvider
from app.orchestration.models.enums import NotificationChannel, NotificationPriority

logger = logging.getLogger(__name__)


class NotificationManager:
    """Central notification dispatcher with provider registry and retry logic."""

    def __init__(self):
        self._providers: dict[str, NotificationProvider] = {}
        self._channel_map: dict[NotificationChannel, str] = {}
        self._stats: dict[str, int] = {
            "delivered": 0,
            "failed": 0,
            "retrying": 0,
            "not_configured": 0,
            "total": 0,
        }
        self._event_bus = None

    def register_provider(
        self,
        provider: NotificationProvider,
        channel: NotificationChannel | None = None,
    ) -> None:
        self._providers[provider.name] = provider
        if channel:
            self._channel_map[channel] = provider.name
        logger.info("Registered notification provider: %s", provider.name)

    def get_provider(self, channel: NotificationChannel) -> NotificationProvider | None:
        provider_name = self._channel_map.get(channel)
        if provider_name:
            return self._providers.get(provider_name)
        return None

    async def send(self, message: NotificationMessage) -> DeliveryResult:
        self._stats["total"] += 1
        provider = self.get_provider(message.channel)
        if not provider:
            self._stats["failed"] += 1
            return DeliveryResult(
                notification_id=message.id,
                channel=message.channel,
                status="failed",
                error=f"No provider registered for channel: {message.channel}",
            )

        valid = await provider.validate(message)
        if not valid:
            self._stats["failed"] += 1
            return DeliveryResult(
                notification_id=message.id,
                channel=message.channel,
                status="failed",
                error=f"Provider '{provider.name}' cannot handle this message",
            )

        result = await provider.send(message)
        status = result.get("status", "failed")
        self._stats[status] = self._stats.get(status, 0) + 1

        return DeliveryResult(
            notification_id=message.id,
            channel=message.channel,
            status=status,
            delivered_at=datetime.now(UTC) if status == "delivered" else None,
            error=result.get("error"),
            attempts=result.get("attempts", 1),
            provider_response=result,
        )

    async def send_batch(self, messages: list[NotificationMessage]) -> list[DeliveryResult]:
        results = await asyncio.gather(*[self.send(m) for m in messages], return_exceptions=True)
        final: list[DeliveryResult] = []
        for i, r in enumerate(results):
            if isinstance(r, Exception):
                final.append(
                    DeliveryResult(
                        notification_id=messages[i].id,
                        channel=messages[i].channel,
                        status="failed",
                        error=str(r),
                    )
                )
            else:
                final.append(r)
        return final

    async def notify(
        self,
        channel: NotificationChannel,
        title: str,
        body: str,
        user_id: str | None = None,
        email: str | None = None,
        push_token: str | None = None,
        webhook_url: str | None = None,
        priority: str = "normal",
        data: dict[str, Any] | None = None,
        workflow_id: str | None = None,
        correlation_id: str | None = None,
    ) -> DeliveryResult:
        msg = NotificationMessage(
            channel=channel,
            title=title,
            body=body,
            priority=NotificationPriority(priority) if isinstance(priority, str) else priority,
            user_id=user_id,
            email=email,
            push_token=push_token,
            webhook_url=webhook_url,
            data=data or {},
            workflow_id=workflow_id,
            correlation_id=correlation_id,
        )
        return await self.send(msg)

    async def notify_workflow_failure(
        self,
        workflow_id: str,
        error: str,
        correlation_id: str | None = None,
    ) -> list[DeliveryResult]:
        channels = [NotificationChannel.IN_APP, NotificationChannel.EMAIL]
        messages = [
            NotificationMessage(
                channel=ch,
                title="Workflow Execution Failed",
                body=f"Workflow {workflow_id} failed with error: {error}",
                priority=NotificationPriority.HIGH,
                workflow_id=workflow_id,
                correlation_id=correlation_id,
                data={"workflow_id": workflow_id, "error": error},
            )
            for ch in channels
        ]
        return await self.send_batch(messages)

    async def notify_critical_alert(
        self,
        tower_id: str,
        alert_type: str,
        details: dict[str, Any],
        correlation_id: str | None = None,
    ) -> list[DeliveryResult]:
        channels = [
            NotificationChannel.IN_APP,
            NotificationChannel.EMAIL,
            NotificationChannel.PUSH,
            NotificationChannel.WEBHOOK,
        ]
        messages = [
            NotificationMessage(
                channel=ch,
                title=f"Critical Alert: {alert_type}",
                body=f"Critical alert for tower {tower_id}: {alert_type}",
                priority=NotificationPriority.CRITICAL,
                data={"tower_id": tower_id, "alert_type": alert_type, **details},
                correlation_id=correlation_id,
            )
            for ch in channels
        ]
        return await self.send_batch(messages)

    async def listen_to_event_bus(self) -> None:
        try:
            from app.events.bus import get_event_bus

            self._event_bus = get_event_bus()
            from app.events.models import EventCategory

            async for event in self._event_bus.stream(
                categories=[EventCategory.WORKFLOW, EventCategory.INSPECTION, EventCategory.SYSTEM]
            ):
                if event.category == EventCategory.WORKFLOW and event.type == "workflow.failed":
                    wf_id = event.data.get("workflow_id", "")
                    error = event.data.get("error", "Unknown error")
                    await self.notify_workflow_failure(
                        workflow_id=wf_id,
                        error=error,
                        correlation_id=event.correlation_id,
                    )
                elif event.category == EventCategory.SYSTEM and event.data.get("critical"):
                    await self.notify_critical_alert(
                        tower_id=event.data.get("tower_id", "unknown"),
                        alert_type=event.type,
                        details=event.data,
                        correlation_id=event.correlation_id,
                    )
        except ImportError:
            logger.warning("Event bus not available, notification event integration disabled")

    def get_stats(self) -> dict:
        return {**self._stats, "providers": list(self._providers.keys())}


_manager: NotificationManager | None = None


def get_notification_manager() -> NotificationManager:
    global _manager
    if _manager is None:
        _manager = NotificationManager()
        register_default_providers(_manager)
    return _manager


def register_default_providers(manager: NotificationManager) -> None:
    from app.notifications.config import get_notification_settings

    settings = get_notification_settings()

    manager.register_provider(EmailProvider(), channel=NotificationChannel.EMAIL)
    manager.register_provider(InAppProvider(), channel=NotificationChannel.IN_APP)
    manager.register_provider(PushProvider(), channel=NotificationChannel.PUSH)
    manager.register_provider(
        WebhookProvider(webhook_secret=settings.fcm_server_key),
        channel=NotificationChannel.WEBHOOK,
    )

    logger.info("Default notification providers registered")
