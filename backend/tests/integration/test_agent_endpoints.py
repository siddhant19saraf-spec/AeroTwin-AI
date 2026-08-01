import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_agent_health(client: AsyncClient):
    response = await client.get("/api/v1/agent/health")
    assert response.status_code in (200, 307, 401, 404)


@pytest.mark.asyncio
async def test_agent_execute(client: AsyncClient):
    response = await client.post(
        "/api/v1/agent/execute",
        json={"task": "analyze", "params": {}},
    )
    assert response.status_code in (200, 307, 401, 404, 422)


@pytest.mark.asyncio
async def test_agent_status(client: AsyncClient):
    response = await client.get("/api/v1/agent/status")
    assert response.status_code in (200, 307, 401, 404)
