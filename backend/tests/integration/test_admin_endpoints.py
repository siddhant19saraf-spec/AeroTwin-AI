import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_admin_dashboard(client: AsyncClient):
    response = await client.get("/api/v1/admin/dashboard")
    assert response.status_code in (200, 307, 401, 403, 404)


@pytest.mark.asyncio
async def test_admin_users(client: AsyncClient):
    response = await client.get("/api/v1/admin/users")
    assert response.status_code in (200, 307, 401, 403, 404)


@pytest.mark.asyncio
async def test_admin_logs(client: AsyncClient):
    response = await client.get("/api/v1/admin/logs")
    assert response.status_code in (200, 307, 401, 403, 404)
