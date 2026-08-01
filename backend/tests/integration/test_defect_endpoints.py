import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_list_defects(client: AsyncClient):
    response = await client.get("/api/v1/defects")
    assert response.status_code in (200, 307, 401)


@pytest.mark.asyncio
async def test_get_defect_nonexistent(client: AsyncClient):
    response = await client.get("/api/v1/defects/00000000-0000-0000-0000-000000000000")
    assert response.status_code in (200, 307, 401, 404)
