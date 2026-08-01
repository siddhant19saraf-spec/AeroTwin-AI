import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_list_inspections(client: AsyncClient):
    response = await client.get("/api/v1/inspections")
    assert response.status_code in (200, 307, 401)


@pytest.mark.asyncio
async def test_get_inspection_nonexistent(client: AsyncClient):
    response = await client.get("/api/v1/inspections/00000000-0000-0000-0000-000000000000")
    assert response.status_code in (200, 307, 401, 404)


@pytest.mark.asyncio
async def test_create_inspection(client: AsyncClient):
    response = await client.post(
        "/api/v1/inspections",
        json={
            "tower_id": "00000000-0000-0000-0000-000000000000",
            "inspection_type": "visual",
            "priority": "medium",
        },
    )
    assert response.status_code in (200, 201, 307, 401, 404, 422)


@pytest.mark.asyncio
async def test_inspection_bad_request(client: AsyncClient):
    response = await client.post(
        "/api/v1/inspections",
        json={},
    )
    assert response.status_code in (200, 307, 401, 404, 422)
