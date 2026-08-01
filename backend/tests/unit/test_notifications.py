"""Tests for the Notifications module."""

from unittest.mock import AsyncMock

import pytest

from app.notifications.manager import NotificationManager
from app.notifications.models import DeliveryResult, NotificationMessage
from app.notifications.providers.base import NotificationProvider
from app.notifications.providers.in_app import InAppProvider, _in_app_store
from app.orchestration.models.enums import NotificationChannel, NotificationPriority

# ── Fixtures ──────────────────────────────────────────────────────────────

@pytest.fixture(autouse=True)
def clear_in_app_store():
    _in_app_store.clear()
    yield
    _in_app_store.clear()


@pytest.fixture
def in_app_provider() -> InAppProvider:
    return InAppProvider()


@pytest.fixture
def notification_manager() -> NotificationManager:
    manager = NotificationManager()
    manager.register_provider(InAppProvider(), channel=NotificationChannel.IN_APP)
    return manager


@pytest.fixture
def notification_message() -> NotificationMessage:
    return NotificationMessage(
        channel=NotificationChannel.IN_APP,
        title="Test Notification",
        body="This is a test notification body",
        user_id="user-001",
        priority=NotificationPriority.NORMAL,
    )


# ── Model Tests ───────────────────────────────────────────────────────────


class TestNotificationMessage:
    def test_creation(self):
        msg = NotificationMessage(
            channel=NotificationChannel.EMAIL,
            title="Alert",
            body="Something happened",
        )
        assert msg.channel == NotificationChannel.EMAIL
        assert msg.title == "Alert"
        assert msg.id is not None
        assert msg.created_at is not None

    def test_default_priority(self):
        msg = NotificationMessage(
            channel=NotificationChannel.IN_APP,
            title="Test",
            body="Body",
        )
        assert msg.priority == NotificationPriority.NORMAL

    def test_with_workflow_and_correlation(self):
        msg = NotificationMessage(
            channel=NotificationChannel.WEBHOOK,
            title="WF Update",
            body="Workflow completed",
            workflow_id="wf-001",
            correlation_id="corr-001",
        )
        assert msg.workflow_id == "wf-001"
        assert msg.correlation_id == "corr-001"

    def test_all_channels(self):
        for channel in NotificationChannel:
            msg = NotificationMessage(channel=channel, title="T", body="B")
            assert msg.channel == channel


class TestDeliveryResult:
    def test_creation(self):
        result = DeliveryResult(
            notification_id="n-001",
            channel=NotificationChannel.EMAIL,
            status="delivered",
        )
        assert result.notification_id == "n-001"
        assert result.status == "delivered"

    def test_failed_result(self):
        result = DeliveryResult(
            notification_id="n-001",
            channel=NotificationChannel.EMAIL,
            status="failed",
            error="Connection timeout",
        )
        assert result.status == "failed"
        assert result.error == "Connection timeout"
        assert result.attempts == 1

    def test_with_provider_response(self):
        result = DeliveryResult(
            notification_id="n-001",
            channel=NotificationChannel.PUSH,
            status="delivered",
            provider_response={"push_id": "push-123"},
        )
        assert result.provider_response["push_id"] == "push-123"


# ── InAppProvider Tests ───────────────────────────────────────────────────


class TestInAppProvider:
    def test_name(self, in_app_provider: InAppProvider):
        assert in_app_provider.name == "in_app"

    async def test_validate_with_user_id(self, in_app_provider: InAppProvider, notification_message: NotificationMessage):
        assert await in_app_provider.validate(notification_message) is True

    async def test_validate_without_user_id(self, in_app_provider: InAppProvider):
        msg = NotificationMessage(
            channel=NotificationChannel.IN_APP,
            title="No User",
            body="No user id",
        )
        assert await in_app_provider.validate(msg) is False

    async def test_send_creates_record(self, in_app_provider: InAppProvider, notification_message: NotificationMessage):
        result = await in_app_provider.send(notification_message)
        assert result["status"] == "delivered"
        assert len(_in_app_store) == 1
        assert _in_app_store[0]["user_id"] == "user-001"
        assert _in_app_store[0]["read"] is False

    async def test_send_without_user_id(self, in_app_provider: InAppProvider):
        msg = NotificationMessage(
            channel=NotificationChannel.IN_APP,
            title="No User",
            body="Test",
        )
        result = await in_app_provider.send(msg)
        assert result["status"] == "delivered"
        assert len(_in_app_store) == 1

    async def test_store_pruning(self, in_app_provider: InAppProvider):
        for i in range(1001):
            msg = NotificationMessage(
                channel=NotificationChannel.IN_APP,
                title=f"Notification {i}",
                body="Body",
                user_id="user-001",
            )
            await in_app_provider.send(msg)
        assert len(_in_app_store) <= 1000

    async def test_send_with_all_fields(self, in_app_provider: InAppProvider):
        msg = NotificationMessage(
            channel=NotificationChannel.IN_APP,
            title="Full",
            body="Full body",
            user_id="user-002",
            priority=NotificationPriority.CRITICAL,
            workflow_id="wf-002",
            correlation_id="corr-002",
            data={"extra": "info"},
        )
        result = await in_app_provider.send(msg)
        assert result["status"] == "delivered"
        assert _in_app_store[0]["workflow_id"] == "wf-002"

    async def test_validate_returns_bool(self, in_app_provider: InAppProvider):
        msg = NotificationMessage(
            channel=NotificationChannel.IN_APP,
            title="Test",
            body="Body",
            user_id="user-1",
        )
        result = await in_app_provider.validate(msg)
        assert isinstance(result, bool)


# ── NotificationManager Tests ─────────────────────────────────────────────


class TestNotificationManager:
    async def test_register_provider(self, notification_manager: NotificationManager):
        assert notification_manager.get_provider(NotificationChannel.IN_APP) is not None

    async def test_send_with_valid_provider(self, notification_manager: NotificationManager, notification_message: NotificationMessage):
        result = await notification_manager.send(notification_message)
        assert result.status == "delivered"
        assert result.notification_id == notification_message.id

    async def test_send_with_invalid_channel(self, notification_manager: NotificationManager):
        msg = NotificationMessage(
            channel=NotificationChannel.SLACK,
            title="Test",
            body="Body",
        )
        result = await notification_manager.send(msg)
        assert result.status == "failed"
        assert "No provider registered" in result.error

    async def test_send_batch(self, notification_manager: NotificationManager):
        messages = [
            NotificationMessage(
                channel=NotificationChannel.IN_APP,
                title=f"Message {i}",
                body=f"Body {i}",
                user_id="user-001",
            )
            for i in range(3)
        ]
        results = await notification_manager.send_batch(messages)
        assert len(results) == 3
        assert all(r.status == "delivered" for r in results)

    async def test_send_batch_with_exception(self, notification_manager: NotificationManager):
        failing_provider = AsyncMock(spec=NotificationProvider)
        failing_provider.name = "failing"
        failing_provider.validate = AsyncMock(return_value=True)
        failing_provider.send = AsyncMock(side_effect=RuntimeError("Send failed"))
        notification_manager.register_provider(failing_provider, channel=NotificationChannel.EMAIL)

        msg = NotificationMessage(
            channel=NotificationChannel.EMAIL,
            title="Fail",
            body="Will fail",
        )
        results = await notification_manager.send_batch([msg])
        assert len(results) == 1
        assert results[0].status == "failed"

    async def test_notify_workflow_failure(self, notification_manager: NotificationManager):
        results = await notification_manager.notify_workflow_failure(
            workflow_id="wf-001",
            error="Something went wrong",
        )
        assert len(results) == 2

    async def test_notify_critical_alert(self, notification_manager: NotificationManager):
        notification_manager.register_provider(
            AsyncMock(spec=NotificationProvider, name="email_mock"),
            channel=NotificationChannel.EMAIL,
        )
        results = await notification_manager.notify_critical_alert(
            tower_id="tower-001",
            alert_type="fire",
            details={"severity": "high"},
        )
        assert len(results) >= 1

    async def test_notify_convenience(self, notification_manager: NotificationManager):
        result = await notification_manager.notify(
            channel=NotificationChannel.IN_APP,
            title="Test",
            body="Test body",
            user_id="user-001",
        )
        assert result.status == "delivered"

    async def test_get_provider_nonexistent(self, notification_manager: NotificationManager):
        provider = notification_manager.get_provider(NotificationChannel.PUSH)
        assert provider is None

    async def test_stats_after_send(self, notification_manager: NotificationManager, notification_message: NotificationMessage):
        await notification_manager.send(notification_message)
        stats = notification_manager.get_stats()
        assert stats["total"] == 1
        assert stats["delivered"] >= 1
        assert "in_app" in stats["providers"]

    async def test_send_batch_mixed_results(self, notification_manager: NotificationManager):
        good = NotificationMessage(
            channel=NotificationChannel.IN_APP,
            title="Good",
            body="Body",
            user_id="user-001",
        )
        bad = NotificationMessage(
            channel=NotificationChannel.SLACK,
            title="Bad",
            body="Body",
        )
        results = await notification_manager.send_batch([good, bad])
        assert results[0].status == "delivered"
        assert results[1].status == "failed"
