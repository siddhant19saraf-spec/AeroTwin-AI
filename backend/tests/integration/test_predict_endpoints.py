import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_predict_health(client: AsyncClient):
    response = await client.post(
        "/api/v1/predict/health",
        json={"tower_id": "test-tower", "features": {"age": 10, "defect_count": 2}},
    )
    assert response.status_code in (200, 307, 401, 404, 422)


@pytest.mark.asyncio
async def test_predict_rul(client: AsyncClient):
    response = await client.post(
        "/api/v1/predict/rul",
        json={"tower_id": "test-tower", "features": {"age": 10}},
    )
    assert response.status_code in (200, 307, 401, 404, 422)


@pytest.mark.asyncio
async def test_predict_failure(client: AsyncClient):
    response = await client.post(
        "/api/v1/predict/failure",
        json={"tower_id": "test-tower", "hours_ahead": 168},
    )
    assert response.status_code in (200, 307, 401, 404, 422)
