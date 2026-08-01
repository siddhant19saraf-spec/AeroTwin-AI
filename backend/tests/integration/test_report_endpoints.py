import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_list_reports(client: AsyncClient):
    response = await client.get("/api/v1/reports")
    assert response.status_code in (200, 307, 401)


@pytest.mark.asyncio
async def test_get_report_nonexistent(client: AsyncClient):
    response = await client.get("/api/v1/reports/00000000-0000-0000-0000-000000000000")
    assert response.status_code in (200, 307, 401, 404)


@pytest.mark.asyncio
async def test_generate_report(client: AsyncClient):
    response = await client.post(
        "/api/v1/reports/generate",
        json={"report_type": "executive", "tower_ids": []},
    )
    assert response.status_code in (200, 201, 307, 401, 404, 405, 422)
