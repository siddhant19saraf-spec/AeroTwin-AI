"""Tests for Phase D7 — agent infrastructure (task queue, context store,
registry, workflow engine, event bus), new agents, and operations APIs."""

import asyncio

import pytest
from httpx import AsyncClient

from app.agents.infra import (
    AgentEventType,
    AgentInfo,
    AgentRegistry,
    AgentTask,
    ContextStore,
    TaskPriority,
    TaskQueue,
    TaskStatus,
    WorkflowEngine,
    WorkflowStatus,
    get_agent_event_bus,
    get_agent_registry,
    get_context_store,
    get_workflow_engine,
)
from app.agents.orchestrator.master import AGENT_CHAIN, start_workflow


class TestContextStore:
    def test_set_get_roundtrip(self):
        store = ContextStore()
        store.set("inspection_result", {"defects": 3})
        assert store.get("inspection_result") == {"defects": 3}

    def test_get_missing_returns_default(self):
        store = ContextStore()
        assert store.get("nope", default=None) is None
        assert store.get("nope", default="x") == "x"

    def test_ttl_expiry(self):
        store = ContextStore(default_ttl_seconds=1)
        store.set("expiring", "value")
        assert store.get("expiring") == "value"
        store._expiry["expiring"] = 0
        assert store.get("expiring") is None

    def test_workflow_namespacing(self):
        store = ContextStore()
        store.set("result", "wf1-value", workflow_id="wf-1")
        store.set("result", "wf2-value", workflow_id="wf-2")
        assert store.get("result", workflow_id="wf-1") == "wf1-value"
        assert store.get("result", workflow_id="wf-2") == "wf2-value"

    def test_workflow_snapshot(self):
        store = ContextStore()
        store.set("a", 1, workflow_id="wf-1")
        store.set("b", 2, workflow_id="wf-1")
        store.set("c", 3, workflow_id="wf-2")
        snapshot = store.workflow_snapshot("wf-1")
        assert snapshot == {"a": 1, "b": 2}

    def test_clear_workflow_removes_only_that_workflow(self):
        store = ContextStore()
        store.set("a", 1, workflow_id="wf-1")
        store.set("b", 2, workflow_id="wf-2")
        removed = store.clear_workflow("wf-1")
        assert removed == 1
        assert store.get("a", workflow_id="wf-1") is None
        assert store.get("b", workflow_id="wf-2") == 2

    def test_delete(self):
        store = ContextStore()
        store.set("k", "v")
        assert store.delete("k") is True
        assert store.delete("k") is False

    def test_singleton(self):
        assert get_context_store() is get_context_store()


class TestAgentRegistry:
    def test_register_and_get(self):
        registry = AgentRegistry()
        info = AgentInfo(name="test_agent", display_name="Test", description="desc")
        registry.register(info)
        assert registry.get("test_agent") is info

    def test_list_agents_includes_health(self):
        registry = get_agent_registry()
        agents = registry.list_agents()
        assert any(a["name"] == "orchestrator" for a in agents)
        assert any(a["name"] == "drone_operations" for a in agents)
        assert any(a["name"] == "notification_agent" for a in agents)
        assert all("health" in a for a in agents)

    def test_health_tracking(self):
        registry = AgentRegistry()
        registry.register(AgentInfo(name="a1", display_name="A1", description=""))
        registry.record_success("a1", 100.0)
        registry.record_success("a1", 300.0)
        registry.record_failure("a1", "boom")
        summary = registry.health_summary()
        assert summary["total_agents"] == 1
        assert summary["total_tasks_executed"] == 3
        assert summary["total_tasks_failed"] == 1
        assert summary["success_rate"] == round(2 / 3, 4)

    def test_find_by_capability(self):
        registry = AgentRegistry()
        registry.register(AgentInfo(
            name="a1", display_name="A1", description="", capabilities=["notify"],
        ))
        registry.register(AgentInfo(
            name="a2", display_name="A2", description="", capabilities=["notify", "report"],
        ))
        assert set(registry.find_by_capability("notify")) == {"a1", "a2"}
        assert registry.find_by_capability("report") == ["a2"]

    def test_singleton_has_full_chain(self):
        registry = get_agent_registry()
        summary = registry.health_summary()
        assert summary["total_agents"] >= 9


class TestTaskQueue:
    @pytest.mark.asyncio
    async def test_enqueue_and_execute(self):
        queue = TaskQueue(worker_count=1)
        executed = []

        async def handler(**kwargs):
            executed.append(kwargs["name"])

        queue.register_handler("test_agent", handler)
        await queue.start()
        try:
            task = queue.enqueue(
                agent_name="test_agent", action="process", args={"name": "job-1"}
            )
            await asyncio.sleep(0.1)
            assert executed == ["job-1"]
            assert queue.get_task(task.id).status == TaskStatus.completed
        finally:
            await queue.stop()

    @pytest.mark.asyncio
    async def test_priority_ordering(self):
        queue = TaskQueue(worker_count=1)
        executed = []

        async def handler(**kwargs):
            executed.append(kwargs["label"])

        queue.register_handler("test_agent", handler)
        await queue.start()
        try:
            queue.enqueue(
                agent_name="test_agent", action="process",
                args={"label": "low"}, priority=TaskPriority.LOW,
            )
            queue.enqueue(
                agent_name="test_agent", action="process",
                args={"label": "high"}, priority=TaskPriority.HIGH,
            )
            queue.enqueue(
                agent_name="test_agent", action="process",
                args={"label": "critical"}, priority=TaskPriority.CRITICAL,
            )
            await asyncio.sleep(0.2)
            assert executed == ["critical", "high", "low"]
        finally:
            await queue.stop()

    @pytest.mark.asyncio
    async def test_retry_on_failure(self):
        queue = TaskQueue(worker_count=1)
        attempts = {"n": 0}

        async def handler(**kwargs):
            attempts["n"] += 1
            if attempts["n"] < 2:
                raise RuntimeError("transient")

        queue.register_handler("test_agent", handler)
        await queue.start()
        try:
            task = queue.enqueue(
                agent_name="test_agent", action="process", max_retries=2
            )
            await asyncio.sleep(2.5)
            assert attempts["n"] == 2
            assert queue.get_task(task.id).status == TaskStatus.completed
            assert queue.get_task(task.id).retry_count == 1
        finally:
            await queue.stop()

    @pytest.mark.asyncio
    async def test_exhausted_retries_fail_task(self):
        queue = TaskQueue(worker_count=1)

        async def handler(**kwargs):
            raise RuntimeError("always fails")

        queue.register_handler("test_agent", handler)
        await queue.start()
        try:
            task = queue.enqueue(
                agent_name="test_agent", action="process", max_retries=1
            )
            await asyncio.sleep(2.5)
            assert queue.get_task(task.id).status == TaskStatus.failed
            assert queue.get_task(task.id).last_error is not None
        finally:
            await queue.stop()

    @pytest.mark.asyncio
    async def test_cancel_pending_task(self):
        queue = TaskQueue(worker_count=0)
        task = queue.enqueue(agent_name="test_agent", action="process")
        assert queue.cancel(task.id) is True
        assert queue.get_task(task.id).status == TaskStatus.cancelled

    @pytest.mark.asyncio
    async def test_timeout(self):
        queue = TaskQueue(worker_count=1)

        async def handler(**kwargs):
            await asyncio.sleep(0.5)

        queue.register_handler("test_agent", handler)
        await queue.start()
        try:
            task = queue.enqueue(
                agent_name="test_agent", action="process", timeout_seconds=0.1
            )
            await asyncio.sleep(0.4)
            assert queue.get_task(task.id).status == TaskStatus.timed_out
        finally:
            await queue.stop()

    def test_stats(self):
        queue = TaskQueue()
        stats = queue.stats()
        assert "pending" in stats
        assert "queued" in stats

    def test_task_fields(self):
        task = AgentTask(
            id="t1", agent_name="a", action="x", priority=TaskPriority.MEDIUM,
        )
        assert task.status == TaskStatus.pending


class TestWorkflowEngine:
    @pytest.mark.asyncio
    async def test_create_and_run(self):
        engine = WorkflowEngine()
        engine.register_step_executor("agent_a", _ok_executor)
        wf = engine.create_workflow("test", ["agent_a", "agent_a"])
        result = await engine.run_workflow(wf.id)
        assert result.status == WorkflowStatus.completed
        assert all(s.status == "completed" for s in result.steps)
        assert result.progress == 100.0

    @pytest.mark.asyncio
    async def test_failed_step_marks_workflow_failed(self):
        engine = WorkflowEngine()
        engine.register_step_executor("ok", _ok_executor)
        engine.register_step_executor("bad", _bad_executor)
        wf = engine.create_workflow("test", ["ok", "bad"])
        result = await engine.run_workflow(wf.id)
        assert result.status == WorkflowStatus.failed
        assert result.error is not None
        assert result.steps[1].status == "failed"

    @pytest.mark.asyncio
    async def test_missing_executor_fails(self):
        engine = WorkflowEngine()
        wf = engine.create_workflow("test", ["ghost"])
        result = await engine.run_workflow(wf.id)
        assert result.status == WorkflowStatus.failed
        assert "No executor" in result.error

    @pytest.mark.asyncio
    async def test_recover_retries_failed_steps(self):
        engine = WorkflowEngine()
        engine.register_step_executor("ok", _ok_executor)
        engine.register_step_executor("bad", _bad_executor)
        wf = engine.create_workflow("test", ["bad", "ok"])
        result = await engine.run_workflow(wf.id)
        assert result.status == WorkflowStatus.failed

        recovered = engine.recover_failed_workflow(wf.id, retry_failed_steps=True)
        assert recovered is not None
        assert recovered.status == WorkflowStatus.pending
        assert recovered.steps[0].status == "pending"
        assert recovered.steps[0].retry_count == 1

    @pytest.mark.asyncio
    async def test_recover_skip_failed_steps(self):
        engine = WorkflowEngine()
        engine.register_step_executor("bad", _bad_executor)
        wf = engine.create_workflow("test", ["bad"])
        await engine.run_workflow(wf.id)
        recovered = engine.recover_failed_workflow(wf.id, skip_failed_steps=True)
        assert recovered is not None
        assert recovered.steps[0].status == "skipped"

    def test_cancel(self):
        engine = WorkflowEngine()
        wf = engine.create_workflow("test", ["ok"])
        assert engine.cancel_workflow(wf.id) is True
        assert wf.status == WorkflowStatus.cancelled
        assert engine.cancel_workflow(wf.id) is False

    def test_list_and_history(self):
        engine = WorkflowEngine()
        wf = engine.create_workflow("test", ["ok"])
        assert engine.list_workflows() and engine.list_workflows()[0]["id"] == wf.id
        assert engine.list_workflows(status=WorkflowStatus.pending)[0]["id"] == wf.id
        assert engine.list_history() == []
        wf.status = WorkflowStatus.completed
        assert engine.list_history()[0]["id"] == wf.id

    def test_master_orchestrator_chain(self):
        wf = start_workflow()
        assert wf.name == "inspection-pipeline"
        assert len(wf.steps) == len(AGENT_CHAIN) == 9
        assert wf.steps[0].agent_name == "weather_intelligence"
        assert wf.steps[-1].agent_name == "notification_agent"

    def test_singleton(self):
        assert get_workflow_engine() is get_workflow_engine()


class TestEventBus:
    def test_publish_delivers_to_sync_subscriber(self):
        bus = get_agent_event_bus()
        received = []

        def handler(event):
            received.append(event)

        bus.subscribe(AgentEventType.workflow_started, handler)
        bus.publish(AgentEventType.workflow_started, "orchestrator", {"id": "w1"})
        assert len(received) == 1
        assert received[0].source == "orchestrator"
        assert received[0].data == {"id": "w1"}

    @pytest.mark.asyncio
    async def test_publish_async_awaits_handler(self):
        from app.agents.infra.event_bus import AgentEventBus
        bus = AgentEventBus()
        received = []

        async def handler(event):
            await asyncio.sleep(0)
            received.append(event)

        bus.subscribe_async(AgentEventType.workflow_completed, handler)
        await bus.publish_async(AgentEventType.workflow_completed, "orchestrator")
        assert len(received) == 1

    def test_history_filtering(self):
        from app.agents.infra.event_bus import AgentEventBus
        bus = AgentEventBus()
        bus.publish(AgentEventType.agent_completed, "vision_inspector")
        bus.publish(AgentEventType.agent_completed, "digital_twin")
        bus.publish(AgentEventType.workflow_failed, "orchestrator")
        assert len(bus.history(AgentEventType.agent_completed)) == 2
        assert len(bus.history(source="orchestrator")) == 1
        assert bus.stats()["total_events"] == 3

    def test_unsubscribe(self):
        from app.agents.infra.event_bus import AgentEventBus
        bus = AgentEventBus()

        def handler(event):
            pass

        bus.subscribe(AgentEventType.task_completed, handler)
        assert bus.unsubscribe(AgentEventType.task_completed, handler) is True
        assert bus.unsubscribe(AgentEventType.task_completed, handler) is False

    def test_event_to_dict(self):
        from app.agents.infra.event_bus import AgentEvent
        event = AgentEvent(type=AgentEventType.task_submitted, source="orchestrator")
        d = event.to_dict()
        assert d["type"] == "task.submitted"
        assert d["source"] == "orchestrator"
        assert "created_at" in d


class TestDroneTools:
    def test_get_drone_telemetry(self):
        from app.agents.tools import get_drone_telemetry
        result = get_drone_telemetry("drone-001")
        assert result["status"] == "success"
        assert "gps_satellites" in result["telemetry"]
        assert "altitude_m" in result["telemetry"]

    def test_get_drone_battery(self):
        from app.agents.tools import get_drone_battery
        result = get_drone_battery("drone-001")
        assert result["status"] == "success"
        assert result["battery"]["percentage"] >= 0
        assert "is_critical" in result["battery"]

    def test_check_geofence(self):
        from app.agents.tools import check_geofence
        result = check_geofence("drone-001", 40.7128, -74.0060)
        assert result["status"] == "success"
        assert result["geofence_check"]["is_inside_allowed_zone"] is True

    def test_get_flight_limits(self):
        from app.agents.tools import get_flight_limits
        result = get_flight_limits("drone-001")
        assert result["status"] == "success"
        assert "max_altitude_m" in result["flight_limits"]
        assert "no_fly_zones" in result["flight_limits"]

    def test_check_flight_health(self):
        from app.agents.tools import check_flight_health
        result = check_flight_health("drone-001")
        assert result["status"] == "success"
        assert result["flight_health"]["is_ready_to_fly"] is True


class TestNewAgents:
    def test_drone_operations_agent_defined(self):
        from app.agents.drone_operations import drone_operations_agent
        assert drone_operations_agent.name == "drone_operations"
        assert drone_operations_agent.output_key == "drone_status"
        tool_names = [getattr(t, "name", getattr(t, "__name__", "")) for t in drone_operations_agent.tools]
        assert any("battery" in n for n in tool_names)
        assert any("geofence" in n for n in tool_names)

    def test_notification_agent_defined(self):
        from app.agents.notification import notification_agent
        assert notification_agent.name == "notification_agent"
        assert notification_agent.output_key == "notifications"
        assert len(notification_agent.tools) == 2

    def test_root_agent_includes_new_agents(self):
        from app.agents.orchestrator import root_agent
        names = [a.name for a in root_agent.sub_agents]
        assert "drone_operations" in names
        assert "notification_agent" in names
        assert names.index("drone_operations") < names.index("vision_inspector")

    def test_new_models_valid(self):
        from app.agents.shared.models import DroneStatus, NotificationSummary
        drone = DroneStatus(drone_id="d1", readiness="ready", battery_percentage=80.0)
        assert drone.readiness == "ready"
        notes = NotificationSummary(notifications_sent=[{"id": "1"}], total_sent=1)
        assert notes.total_sent == 1


class TestAgentOperationsAPI:
    @pytest.mark.asyncio
    async def test_registry_endpoint(self, client: AsyncClient):
        response = await client.get("/api/v1/agent/registry")
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "ok"
        names = [a["name"] for a in body["agents"]]
        assert "drone_operations" in names
        assert "notification_agent" in names
        assert body["summary"]["total_agents"] >= 9

    @pytest.mark.asyncio
    async def test_workflows_endpoint(self, client: AsyncClient):
        engine = get_workflow_engine()
        wf = engine.create_workflow("api-test", ["weather_intelligence"])
        response = await client.get("/api/v1/agent/workflows")
        assert response.status_code == 200
        assert any(w["id"] == wf.id for w in response.json()["workflows"])

    @pytest.mark.asyncio
    async def test_workflow_detail_and_cancel(self, client: AsyncClient):
        engine = get_workflow_engine()
        wf = engine.create_workflow("detail-test", ["weather_intelligence"])
        response = await client.get(f"/api/v1/agent/workflows/{wf.id}")
        assert response.status_code == 200
        assert response.json()["workflow"]["id"] == wf.id

        response = await client.post(f"/api/v1/agent/workflows/{wf.id}/cancel")
        assert response.status_code == 200
        assert response.json()["cancelled"] is True

    @pytest.mark.asyncio
    async def test_recover_endpoint_not_found(self, client: AsyncClient):
        response = await client.post("/api/v1/agent/workflows/does-not-exist/recover")
        assert response.status_code == 200
        assert response.json()["status"] == "not_found"

    @pytest.mark.asyncio
    async def test_task_queue_endpoint(self, client: AsyncClient):
        response = await client.get("/api/v1/agent/task-queue")
        assert response.status_code == 200
        assert "queue" in response.json()

    @pytest.mark.asyncio
    async def test_events_endpoint(self, client: AsyncClient):
        bus = get_agent_event_bus()
        bus.publish(AgentEventType.workflow_started, "orchestrator", {"test": True})
        response = await client.get("/api/v1/agent/events")
        assert response.status_code == 200
        assert response.json()["stats"]["total_events"] >= 1

    @pytest.mark.asyncio
    async def test_health_endpoint_lists_all_agents(self, client: AsyncClient):
        response = await client.get("/api/v1/agent/health")
        assert response.status_code in (200, 307, 401)
        if response.status_code == 200:
            body = response.json()
            assert body["total_agents"] == 9
            assert "registry_summary" in body


async def _ok_executor(context=None, **kwargs):
    return {"ok": True}


async def _bad_executor(context=None, **kwargs):
    raise RuntimeError("step failed")
