"""
AeroTwin AI — In-App Notification Provider

Stores notifications in the database for retrieval by the frontend.
Integrates with the real-time system for live delivery.
"""

import logging
from datetime import UTC, datetime

from app.notifications.models import NotificationMessage
from app.notifications.providers.base import NotificationProvider

logger = logging.getLogger(__name__)

_in_app_store: list[dict] = []


class InAppProvider(NotificationProvider):
    @property
    def name(self) -> str:
        return "in_app"

    async def validate(self, message: NotificationMessage) -> bool:
        return bool(message.user_id)

    async def send(self, message: NotificationMessage) -> dict:
        record = {
            "id": message.id,
            "user_id": message.user_id,
            "title": message.title,
            "body": message.body,
            "priority": message.priority.value if message.priority else "normal",
            "data": message.data,
            "channel": message.channel.value,
            "workflow_id": message.workflow_id,
            "correlation_id": message.correlation_id,
            "read": False,
            "created_at": datetime.now(UTC).isoformat(),
        }
        _in_app_store.append(record)

        if len(_in_app_store) > 1000:
            _in_app_store[:] = _in_app_store[-1000:]

        try:
            from app.realtime.models import WSMessage
            from app.realtime.websocket_manager import get_ws_manager

            ws_manager = get_ws_manager()
            ws_msg = WSMessage(
                type="notification",
                data=record,
                correlation_id=message.correlation_id,
            )
            if message.user_id:
                await ws_manager.broadcast_to_room(f"user:{message.user_id}", ws_msg)
            else:
                await ws_manager.broadcast_to_room("dashboard", ws_msg)
        except Exception:
            logger.debug("WebSocket broadcast unavailable for in-app notification")

        try:
            from app.events.bus import get_event_bus
            from app.events.models import Event, EventCategory

            event_bus = get_event_bus()
            await event_bus.publish(
                Event(
                    type="notification.sent",
                    category=EventCategory.NOTIFICATION,
                    source="notifications.in_app",
                    data=record,
                    correlation_id=message.correlation_id,
                )
            )
        except ImportError:
            logger.debug("Event bus unavailable for notification event")

        logger.info("In-app notification stored for user %s: %s", message.user_id, message.title)
        return {
            "status": "delivered",
            "provider": self.name,
            "notification_id": message.id,
            "user_id": message.user_id,
        }
