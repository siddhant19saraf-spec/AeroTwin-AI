from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class NotificationSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="AEROTWIN_NOTIFY_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    smtp_host: str | None = Field(default=None)
    smtp_port: int = Field(default=587)
    smtp_username: str | None = Field(default=None)
    smtp_password: str | None = Field(default=None)
    smtp_use_tls: bool = Field(default=True)
    from_email: str = Field(default="noreply@aerotwin.ai")
    from_name: str = Field(default="AeroTwin AI")

    fcm_server_key: str | None = Field(default=None)
    fcm_enabled: bool = Field(default=False)

    default_webhook_url: str | None = Field(default=None)

    max_in_app_notifications: int = Field(default=100, ge=10, le=1000)

    retry_delivery_on_failure: bool = Field(default=True)
    max_delivery_retries: int = Field(default=3)
    delivery_timeout_seconds: int = Field(default=30)


@lru_cache
def get_notification_settings() -> NotificationSettings:
    return NotificationSettings()
