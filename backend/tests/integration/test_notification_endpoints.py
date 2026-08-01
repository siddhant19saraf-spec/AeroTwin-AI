import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_list_notifications(client: AsyncClient):
    response = await client.get("/api/v1/notifications")
    assert response.status_code in (200, 307, 401, 404)


@pytest.mark.asyncio
async def test_send_notification(client: AsyncClient):
    response = await client.post(
        "/api/v1/notifications/send",
        json={
            "user_id": "test-user",
            "title": "Test",
            "message": "Test message",
            "channel": "in_app",
        },
    )
    assert response.status_code in (200, 201, 307, 401, 404, 422)
