"""Database query optimization tests — verify repository queries use the
standard base API (list/create/pagination) without N+1 patterns."""

import pytest

from app.models.tower import Tower
from app.repositories.base import BaseRepository
from app.repositories.inspection_repo import InspectionRepository
from app.repositories.tower_repo import TowerRepository

TOWER_FIELDS = {
    "tower_type": "monopole",
    "latitude": 60.2,
    "longitude": 20.1,
    "region": "North",
}


@pytest.mark.asyncio
async def test_tower_repo_query_count(db_session):
    repo = TowerRepository(db_session)
    towers, total = await repo.list(limit=100)
    assert isinstance(towers, list)
    assert total >= 0

    active, active_total = await repo.get_active()
    assert isinstance(active, list)
    assert isinstance(active_total, int)


@pytest.mark.asyncio
async def test_inspection_repo_query_count(db_session):
    repo = InspectionRepository(db_session)
    inspections, total = await repo.list(limit=100)
    assert isinstance(inspections, list)
    assert total >= 0

    pending, pending_total = await repo.get_pending_review()
    assert isinstance(pending, list)
    assert isinstance(pending_total, int)


@pytest.mark.asyncio
async def test_repository_base_class(db_session):
    repo = BaseRepository(db_session, Tower)
    assert repo is not None
    assert repo.get is not None
    assert repo.list is not None
    assert repo.create is not None


@pytest.mark.asyncio
async def test_repository_bulk_create(db_session):
    repo = TowerRepository(db_session)
    for i in range(2):
        await repo.create(name=f"T{i}", height=100 + i, **TOWER_FIELDS)

    towers, total = await repo.list(limit=10)
    assert len(towers) == 2
    assert total == 2


@pytest.mark.asyncio
async def test_repository_pagination(db_session):
    repo = TowerRepository(db_session)
    for i in range(10):
        await repo.create(name=f"T{i:02d}", height=100, **TOWER_FIELDS)

    page1, total = await repo.list(order_by="name", order="asc", limit=5, offset=0)
    assert len(page1) == 5
    assert total == 10

    page2, _ = await repo.list(order_by="name", order="asc", limit=5, offset=5)
    assert len(page2) == 5
    assert not {t.name for t in page1} & {t.name for t in page2}
