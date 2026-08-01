"""
AeroTwin AI — Push Notification Provider

Delivers push notifications via Firebase Cloud Messaging (FCM).
Supports data messages and notification messages.
"""

import logging

from app.notifications.config import get_notification_settings
from app.notifications.models import NotificationMessage
from app.notifications.providers.base import NotificationProvider

logger = logging.getLogger(__name__)


class PushProvider(NotificationProvider):
    @property
    def name(self) -> str:
        return "push"

    async def validate(self, message: NotificationMessage) -> bool:
        return bool(message.push_token)

    async def send(self, message: NotificationMessage) -> dict:
        settings = get_notification_settings()
        if not settings.fcm_enabled or not settings.fcm_server_key:
            logger.warning("FCM not configured, skipping push delivery")
            return {
                "status": "not_configured",
                "provider": self.name,
                "notification_id": message.id,
            }

        try:
            import firebase_admin
            from firebase_admin import credentials, messaging

            try:
                app = firebase_admin.get_app()
            except ValueError:
                cred = credentials.ApplicationDefault()
                app = firebase_admin.initialize_app(cred)

            fcm_message = messaging.Message(
                notification=messaging.Notification(
                    title=message.title,
                    body=message.body,
                ),
                data={str(k): str(v) for k, v in message.data.items()},
                token=message.push_token,
            )

            response = messaging.send(fcm_message)
            logger.info(
                "Push notification sent to token %s: %s",
                message.push_token[:8],
                response,
            )
            return {
                "status": "delivered",
                "provider": self.name,
                "notification_id": message.id,
                "fcm_message_id": response,
            }
        except ImportError:
            logger.warning("firebase-admin not installed, push delivery unavailable")
            return {
                "status": "not_configured",
                "provider": self.name,
                "notification_id": message.id,
                "error": "firebase-admin package not installed",
            }
        except Exception as exc:
            logger.error("Failed to send push notification: %s", exc)
            return {
                "status": "failed",
                "provider": self.name,
                "notification_id": message.id,
                "error": str(exc),
            }
