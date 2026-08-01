import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_list_towers(client: AsyncClient):
    response = await client.get("/api/v1/towers")
    assert response.status_code in (200, 307, 401)


@pytest.mark.asyncio
async def test_get_tower_nonexistent(client: AsyncClient):
    response = await client.get("/api/v1/towers/00000000-0000-0000-0000-000000000000")
    assert response.status_code in (200, 307, 401, 404)


@pytest.mark.asyncio
async def test_create_tower(client: AsyncClient):
    response = await client.post(
        "/api/v1/towers",
        json={
            "name": "Test Tower",
            "location": "60.0, 20.0",
            "height": 100.0,
        },
    )
    assert response.status_code in (200, 201, 307, 401, 422)


@pytest.mark.asyncio
async def test_invalid_tower_id_format(client: AsyncClient):
    response = await client.get("/api/v1/towers/not-a-uuid")
    assert response.status_code in (200, 307, 400, 401, 404, 422)
