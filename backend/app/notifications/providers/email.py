"""
AeroTwin AI — Email Notification Provider

Delivers notifications via SMTP email using the configured SMTP server.
Supports HTML templates, plain text fallback, and attachments.
"""

import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from app.notifications.config import get_notification_settings
from app.notifications.models import NotificationMessage
from app.notifications.providers.base import NotificationProvider

logger = logging.getLogger(__name__)


class EmailProvider(NotificationProvider):
    @property
    def name(self) -> str:
        return "email"

    async def validate(self, message: NotificationMessage) -> bool:
        return bool(message.email)

    async def send(self, message: NotificationMessage) -> dict:
        settings = get_notification_settings()
        if not settings.smtp_host:
            logger.warning("SMTP not configured, skipping email delivery")
            return {
                "status": "not_configured",
                "provider": self.name,
                "notification_id": message.id,
            }

        msg = MIMEMultipart("alternative")
        msg["From"] = f"{settings.from_name} <{settings.from_email}>"
        msg["To"] = message.email
        msg["Subject"] = message.title

        body = message.body
        if message.template:
            body = message.template_data.get("html_body", message.body)

        msg.attach(MIMEText(body, "html" if message.template else "plain"))

        try:
            import aiosmtplib

            await aiosmtplib.send(
                msg,
                hostname=settings.smtp_host,
                port=settings.smtp_port,
                username=settings.smtp_username,
                password=settings.smtp_password,
                use_tls=settings.smtp_use_tls,
                timeout=settings.delivery_timeout_seconds,
            )
            logger.info("Email sent to %s: %s", message.email, message.title)
            return {
                "status": "delivered",
                "provider": self.name,
                "notification_id": message.id,
                "email": message.email,
            }
        except Exception as exc:
            logger.error("Failed to send email to %s: %s", message.email, exc)
            return {
                "status": "failed",
                "provider": self.name,
                "notification_id": message.id,
                "error": str(exc),
            }
