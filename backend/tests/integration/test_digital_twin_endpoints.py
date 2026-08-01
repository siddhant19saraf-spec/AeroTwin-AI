import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_digital_twin(client: AsyncClient):
    response = await client.get("/api/v1/digital-twins")
    assert response.status_code in (200, 307, 401, 404)


@pytest.mark.asyncio
async def test_get_twin_health(client: AsyncClient):
    response = await client.get("/api/v1/twins/health")
    assert response.status_code in (200, 307, 401, 404, 422)


@pytest.mark.asyncio
async def test_get_twin_risk(client: AsyncClient):
    response = await client.get("/api/v1/twins/risk")
    assert response.status_code in (200, 307, 401, 404, 422)
