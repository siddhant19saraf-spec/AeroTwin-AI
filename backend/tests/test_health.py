"""
AeroTwin AI — Health Endpoint Tests

Verifies that liveness, readiness, and startup probes
return correct status codes and response structures.
"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_liveness(client: AsyncClient) -> None:
    """GET /health/live should return 200 without database dependency."""
    response = await client.get("/api/v1/health/live")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "version" in data
    assert "timestamp" in data


@pytest.mark.asyncio
async def test_readiness(client: AsyncClient) -> None:
    """GET /health/ready should return 200 when database is reachable."""
    response = await client.get("/api/v1/health/ready")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["database"] == "ok"


@pytest.mark.asyncio
async def test_startup(client: AsyncClient) -> None:
    """GET /health/startup should verify database connectivity."""
    response = await client.get("/api/v1/health/startup")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["database"] == "ok"
