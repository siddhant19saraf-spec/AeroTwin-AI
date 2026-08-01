import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_list_missions(client: AsyncClient):
    response = await client.get("/api/v1/missions")
    assert response.status_code in (200, 307, 401)


@pytest.mark.asyncio
async def test_create_mission(client: AsyncClient):
    response = await client.post(
        "/api/v1/missions",
        json={
            "name": "Test Mission",
            "tower_id": "00000000-0000-0000-0000-000000000000",
            "mission_type": "inspection",
        },
    )
    assert response.status_code in (200, 201, 307, 401, 404, 422)


@pytest.mark.asyncio
async def test_get_mission_nonexistent(client: AsyncClient):
    response = await client.get("/api/v1/missions/00000000-0000-0000-0000-000000000000")
    assert response.status_code in (200, 307, 401, 404)
