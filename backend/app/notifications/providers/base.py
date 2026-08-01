from abc import ABC, abstractmethod

from app.notifications.models import NotificationMessage


class NotificationProvider(ABC):
    """Base class for all notification delivery providers."""

    @abstractmethod
    async def send(self, message: "NotificationMessage") -> dict:
        """Send a notification. Returns delivery result dict with status."""
        ...

    @abstractmethod
    async def validate(self, message: "NotificationMessage") -> bool:
        """Validate that this provider can handle the message."""
        ...

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider name for identification."""
        ...
