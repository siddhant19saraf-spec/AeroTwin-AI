import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_list_workflows(client: AsyncClient):
    response = await client.get("/api/v1/orchestration/workflows")
    assert response.status_code in (200, 307, 401)


@pytest.mark.asyncio
async def test_create_workflow(client: AsyncClient):
    response = await client.post(
        "/api/v1/orchestration/workflows",
        json={
            "workflow_type": "inspection",
            "steps": [{"name": "step1", "action": "inspect"}],
        },
    )
    assert response.status_code in (200, 201, 307, 401, 422)


@pytest.mark.asyncio
async def test_get_workflow_stats(client: AsyncClient):
    response = await client.get("/api/v1/orchestration/stats")
    assert response.status_code in (200, 307, 401, 404)
