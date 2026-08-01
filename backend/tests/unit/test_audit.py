"""Tests for the Audit Trail module."""

from datetime import datetime, timedelta

import pytest

from app.audit.models import AuditEntry, AuditQuery
from app.audit.recorder import AuditRecorder, record_audit_entry

# ── Fixtures ──────────────────────────────────────────────────────────────

@pytest.fixture
def recorder() -> AuditRecorder:
    return AuditRecorder(max_entries=100)


@pytest.fixture
def sample_entry() -> AuditEntry:
    return AuditEntry(
        actor="system",
        action="workflow.created",
        resource_type="workflow",
        resource_id="wf-001",
        details="Workflow created for inspection",
        status="success",
        workflow_id="wf-001",
    )


# ── AuditEntry Model Tests ────────────────────────────────────────────────


class TestAuditEntry:
    def test_creation(self):
        entry = AuditEntry(
            action="workflow.started",
            resource_type="workflow",
        )
        assert entry.id is not None
        assert entry.action == "workflow.started"
        assert entry.actor == "system"
        assert entry.actor_type == "system"
        assert entry.status == "success"

    def test_with_all_fields(self):
        entry = AuditEntry(
            actor="admin",
            actor_type="user",
            agent="vision_inspector",
            action="inspection.completed",
            resource_type="inspection",
            resource_id="insp-001",
            details="Inspection completed successfully",
            input_data={"tower_id": "tower-001"},
            output_data={"defects_found": 3},
            decision="approve",
            duration_ms=1234.5,
            confidence=0.95,
            status="success",
            workflow_id="wf-001",
            correlation_id="corr-001",
            ip_address="192.168.1.1",
            user_agent="pytest/1.0",
        )
        assert entry.actor == "admin"
        assert entry.duration_ms == 1234.5
        assert entry.confidence == 0.95
        assert entry.ip_address == "192.168.1.1"

    def test_default_timestamp(self):
        entry = AuditEntry(action="test", resource_type="test")
        assert entry.timestamp is not None

    def test_default_id(self):
        entry = AuditEntry(action="test", resource_type="test")
        assert len(entry.id) > 0


class TestAuditQuery:
    def test_creation(self):
        query = AuditQuery(actor="system", action="workflow.created")
        assert query.actor == "system"
        assert query.action == "workflow.created"
        assert query.page == 1
        assert query.page_size == 50

    def test_with_time_range(self):
        now = datetime.utcnow()
        query = AuditQuery(start_time=now - timedelta(hours=1), end_time=now)
        assert query.start_time is not None
        assert query.end_time is not None


# ── AuditRecorder Tests ───────────────────────────────────────────────────


class TestAuditRecorder:
    async def test_record(self, recorder: AuditRecorder, sample_entry: AuditEntry):
        await recorder.record(sample_entry)
        stats = await recorder.get_stats()
        assert stats["total_entries"] == 1

    async def test_query_with_filters(self, recorder: AuditRecorder, sample_entry: AuditEntry):
        await recorder.record(sample_entry)
        query = AuditQuery(actor="system")
        results = await recorder.query(query)
        assert len(results) == 1
        assert results[0].action == "workflow.created"

    async def test_query_by_action(self, recorder: AuditRecorder):
        e1 = AuditEntry(action="workflow.created", resource_type="workflow")
        e2 = AuditEntry(action="workflow.completed", resource_type="workflow")
        await recorder.record(e1)
        await recorder.record(e2)
        query = AuditQuery(action="workflow.created")
        results = await recorder.query(query)
        assert len(results) == 1
        assert results[0].action == "workflow.created"

    async def test_query_by_resource_type(self, recorder: AuditRecorder):
        e1 = AuditEntry(action="inspection.started", resource_type="inspection")
        e2 = AuditEntry(action="workflow.started", resource_type="workflow")
        await recorder.record(e1)
        await recorder.record(e2)
        query = AuditQuery(resource_type="inspection")
        results = await recorder.query(query)
        assert len(results) == 1

    async def test_query_by_status(self, recorder: AuditRecorder):
        e1 = AuditEntry(action="test", resource_type="test", status="success")
        e2 = AuditEntry(action="test", resource_type="test", status="failure")
        await recorder.record(e1)
        await recorder.record(e2)
        query = AuditQuery(status="failure")
        results = await recorder.query(query)
        assert len(results) == 1

    async def test_get_by_id(self, recorder: AuditRecorder, sample_entry: AuditEntry):
        await recorder.record(sample_entry)
        found = await recorder.get_by_id(sample_entry.id)
        assert found is not None
        assert found.id == sample_entry.id

    async def test_get_by_id_nonexistent(self, recorder: AuditRecorder):
        found = await recorder.get_by_id("nonexistent-id")
        assert found is None

    async def test_get_by_workflow(self, recorder: AuditRecorder):
        e1 = AuditEntry(action="step.1", resource_type="workflow", workflow_id="wf-001")
        e2 = AuditEntry(action="step.2", resource_type="workflow", workflow_id="wf-001")
        e3 = AuditEntry(action="other", resource_type="workflow", workflow_id="wf-002")
        await recorder.record(e1)
        await recorder.record(e2)
        await recorder.record(e3)
        results = await recorder.get_by_workflow("wf-001")
        assert len(results) == 2

    async def test_get_by_resource(self, recorder: AuditRecorder):
        e1 = AuditEntry(action="update", resource_type="tower", resource_id="tower-001")
        e2 = AuditEntry(action="update", resource_type="tower", resource_id="tower-002")
        await recorder.record(e1)
        await recorder.record(e2)
        results = await recorder.get_by_resource("tower", "tower-001")
        assert len(results) == 1

    async def test_get_stats(self, recorder: AuditRecorder):
        e1 = AuditEntry(action="create", resource_type="workflow", status="success")
        e2 = AuditEntry(action="delete", resource_type="tower", status="failure")
        await recorder.record(e1)
        await recorder.record(e2)
        stats = await recorder.get_stats()
        assert stats["total_entries"] == 2
        assert stats["actions"]["create"] == 1
        assert stats["statuses"]["success"] == 1
        assert stats["resources"]["workflow"] == 1

    async def test_record_audit_entry_convenience(self):
        entry = await record_audit_entry(
            action="test.action",
            resource_type="test",
            resource_id="res-001",
            actor="tester",
            details="Testing convenience function",
            status="success",
        )
        assert isinstance(entry, AuditEntry)
        assert entry.action == "test.action"
        assert entry.resource_id == "res-001"

    async def test_auto_pruning(self):
        recorder = AuditRecorder(max_entries=5)
        for i in range(10):
            entry = AuditEntry(action=f"event.{i}", resource_type="test")
            await recorder.record(entry)
        stats = await recorder.get_stats()
        assert stats["total_entries"] <= 5

    async def test_query_pagination(self, recorder: AuditRecorder):
        for i in range(10):
            entry = AuditEntry(action=f"event.{i}", resource_type="test")
            await recorder.record(entry)
        query = AuditQuery(page=1, page_size=3)
        results = await recorder.query(query)
        assert len(results) == 3

    async def test_query_ordering(self, recorder: AuditRecorder):
        entries = []
        for i in range(3):
            entry = AuditEntry(action=f"event.{i}", resource_type="test")
            await recorder.record(entry)
            entries.append(entry)
        results = await recorder.query(AuditQuery())
        timestamps = [r.timestamp for r in results]
        assert timestamps == sorted(timestamps, reverse=True)

    async def test_export(self, recorder: AuditRecorder):
        await recorder.record(AuditEntry(action="a", resource_type="t"))
        await recorder.record(AuditEntry(action="b", resource_type="t"))
        exported = await recorder.export()
        assert len(exported) == 2

    async def test_clear(self, recorder: AuditRecorder):
        await recorder.record(AuditEntry(action="a", resource_type="t"))
        await recorder.clear()
        stats = await recorder.get_stats()
        assert stats["total_entries"] == 0

    async def test_get_by_resource_no_match(self, recorder: AuditRecorder):
        results = await recorder.get_by_resource("tower", "nonexistent")
        assert results == []

    async def test_get_by_workflow_no_match(self, recorder: AuditRecorder):
        results = await recorder.get_by_workflow("nonexistent")
        assert results == []
