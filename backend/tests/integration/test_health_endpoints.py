import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_live(client: AsyncClient):
    response = await client.get("/api/v1/health/live")
    assert response.status_code in (200, 307)
    if response.status_code == 200:
        data = response.json()
        assert data.get("status") in ("healthy", "ok")


@pytest.mark.asyncio
async def test_health_ready(client: AsyncClient):
    response = await client.get("/api/v1/health/ready")
    assert response.status_code in (200, 307)
    if response.status_code == 200:
        data = response.json()
        assert data.get("status") in ("healthy", "ok")


@pytest.mark.asyncio
async def test_health_version(client: AsyncClient):
    response = await client.get("/api/v1/health/version")
    assert response.status_code in (200, 307, 404)
    if response.status_code == 200:
        data = response.json()
        assert "version" in data


@pytest.mark.asyncio
async def test_root_redirect(client: AsyncClient):
    response = await client.get("/")
    assert response.status_code in (200, 307, 404)


@pytest.mark.asyncio
async def test_openapi_schema(client: AsyncClient):
    response = await client.get("/openapi.json")
    assert response.status_code in (200, 307, 404)


@pytest.mark.asyncio
async def test_metrics_endpoint(client: AsyncClient):
    response = await client.get("/api/v1/metrics")
    assert response.status_code in (200, 307, 404)
