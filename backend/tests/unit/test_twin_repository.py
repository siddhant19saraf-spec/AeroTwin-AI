"""Tests for the enhanced twin repository with version management."""

import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.models.digital_twin import DigitalTwinState
from app.repositories.twin_repository import (
    TwinHealthRecordRepository,
    TwinStateRepository,
    TwinSyncLogRepository,
)


class TestTwinStateRepository:
    @pytest.fixture
    def repo(self):
        session = AsyncMock()
        repo = TwinStateRepository(session)
        return repo

    @pytest.mark.asyncio
    async def test_get_latest(self, repo):
        state = DigitalTwinState(
            tower_id=uuid.uuid4(), version=3, snapshot={}
        )
        result = MagicMock()
        result.scalar_one_or_none.return_value = state
        repo.session.execute.return_value = result
        latest = await repo.get_latest(uuid.uuid4())
        assert latest is not None
        assert latest.version == 3

    @pytest.mark.asyncio
    async def test_get_latest_empty(self, repo):
        result = MagicMock()
        result.scalar_one_or_none.return_value = None
        repo.session.execute.return_value = result
        latest = await repo.get_latest(uuid.uuid4())
        assert latest is None

    @pytest.mark.asyncio
    async def test_get_version(self, repo):
        tower_id = uuid.uuid4()
        state = DigitalTwinState(
            tower_id=tower_id, version=2, snapshot={"key": "val"}
        )
        result = MagicMock()
        result.scalar_one_or_none.return_value = state
        repo.session.execute.return_value = result
        found = await repo.get_version(tower_id, 2)
        assert found is not None
        assert found.version == 2

    @pytest.mark.asyncio
    async def test_compare_versions_both_exist(self, repo):
        tower_id = uuid.uuid4()
        v1 = DigitalTwinState(
            tower_id=tower_id, version=1,
            snapshot={"structural": 82, "electrical": 78},
            health_score=80.0,
        )
        v2 = DigitalTwinState(
            tower_id=tower_id, version=2,
            snapshot={"structural": 75, "electrical": 78, "communication": 90},
            delta={"structural": -7},
            health_score=73.0,
        )
        result1 = MagicMock()
        result1.scalar_one_or_none.return_value = v1
        result2 = MagicMock()
        result2.scalar_one_or_none.return_value = v2
        repo.session.execute.side_effect = [result1, result2]
        diff = await repo.compare_versions(tower_id, 1, 2)
        assert diff["from_version"] == 1
        assert diff["to_version"] == 2
        assert "health_change" in diff
        assert "changed_values" in diff
        assert "structural" in diff["changed_values"]

    @pytest.mark.asyncio
    async def test_compare_versions_missing(self, repo):
        tower_id = uuid.uuid4()
        result1 = MagicMock()
        result1.scalar_one_or_none.return_value = None
        result2 = MagicMock()
        result2.scalar_one_or_none.return_value = None
        repo.session.execute.side_effect = [result1, result2]
        diff = await repo.compare_versions(tower_id, 1, 99)
        assert "error" in diff

    @pytest.mark.asyncio
    async def test_create_snapshot_first_version(self, repo):
        tower_id = uuid.uuid4()
        result = MagicMock()
        result.scalar_one_or_none.return_value = None
        repo.session.execute.return_value = result
        repo.create = AsyncMock()
        repo.create.return_value = DigitalTwinState(
            tower_id=tower_id, version=1, snapshot={"status": "active"}
        )
        created = await repo.create_snapshot(
            tower_id, {"status": "active"}, health_score=95.0
        )
        repo.create.assert_called_once()
        assert created.version == 1


class TestTwinHealthRecordRepository:
    @pytest.mark.asyncio
    async def test_get_trend_empty(self):
        session = AsyncMock()
        repo = TwinHealthRecordRepository(session)
        result = MagicMock()
        result.scalars.return_value.all.return_value = []
        session.execute.return_value = result
        trend = await repo.get_trend(uuid.uuid4())
        assert trend == []


class TestTwinSyncLogRepository:
    @pytest.mark.asyncio
    async def test_get_logs_empty(self):
        session = AsyncMock()
        repo = TwinSyncLogRepository(session)
        result = MagicMock()
        result.scalars.return_value.all.return_value = []
        session.execute.return_value = result
        count_result = MagicMock()
        count_result.scalar_one.return_value = 0
        repo.session.execute.side_effect = [count_result, result]
        logs, total = await repo.get_logs(uuid.uuid4())
        assert logs == []
        assert total == 0
