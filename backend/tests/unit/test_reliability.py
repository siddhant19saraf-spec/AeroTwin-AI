import pytest

from app.reliability.bulkhead import Bulkhead, BulkheadFullError
from app.reliability.circuit_breaker import CircuitBreaker, CircuitBreakerOpenError, CircuitState
from app.reliability.dead_letter_queue import DeadLetterQueue, get_dead_letter_queue
from app.reliability.graceful_shutdown import GracefulShutdown, ShutdownPhase


class TestCircuitBreaker:
    async def test_closed_by_default(self):
        cb = CircuitBreaker("test")
        assert cb.state == CircuitState.CLOSED

    async def test_opens_after_threshold_failures(self):
        cb = CircuitBreaker("test", failure_threshold=3, recovery_timeout=60)
        async def fail():
            raise ValueError("fail")
        for _ in range(3):
            with pytest.raises(ValueError):
                await cb.call(fail)
        assert cb.state == CircuitState.OPEN

    async def test_closed_under_threshold(self):
        cb = CircuitBreaker("test", failure_threshold=3)
        async def fail():
            raise ValueError("fail")
        for _ in range(2):
            with pytest.raises(ValueError):
                await cb.call(fail)
        assert cb.state == CircuitState.CLOSED

    async def test_allows_call_when_closed(self):
        cb = CircuitBreaker("test")
        result = await cb.call(lambda: "ok")
        assert result == "ok"

    async def test_rejects_call_when_open(self):
        cb = CircuitBreaker("test", failure_threshold=1, recovery_timeout=60)
        async def fail():
            raise ValueError("fail")
        with pytest.raises(ValueError):
            await cb.call(fail)
        with pytest.raises(CircuitBreakerOpenError):
            await cb.call(lambda: "ok")

    async def test_async_function_call(self):
        cb = CircuitBreaker("async_test")
        async def async_fn():
            return "async_ok"
        result = await cb.call(async_fn)
        assert result == "async_ok"

    async def test_get_stats(self):
        cb = CircuitBreaker("stats_test")
        stats = await cb.get_stats()
        assert stats["name"] == "stats_test"
        assert stats["state"] == "closed"
        assert stats["failure_count"] == 0

    async def test_singleton(self):
        from app.reliability import get_circuit_breaker
        cb1 = get_circuit_breaker("singleton_test")
        cb2 = get_circuit_breaker("singleton_test")
        assert cb1 is cb2


class TestDeadLetterQueue:
    async def test_push_and_get_all(self):
        dlq = DeadLetterQueue(max_size=100)
        await dlq.push("msg1", "test_queue", {"key": "val"}, "test error", "ValueError")
        records = await dlq.get_all()
        assert len(records) == 1
        assert records[0].message_id == "msg1"
        assert records[0].queue == "test_queue"

    async def test_push_exceeds_max(self):
        dlq = DeadLetterQueue(max_size=2)
        await dlq.push("msg1", "q", {}, "e1")
        await dlq.push("msg2", "q", {}, "e2")
        await dlq.push("msg3", "q", {}, "e3")
        records = await dlq.get_all()
        assert len(records) == 2

    async def test_replay_message(self):
        dlq = DeadLetterQueue()
        await dlq.push("replay-1", "q", {}, "err")
        record = await dlq.replay("replay-1")
        assert record is not None
        assert record.message_id == "replay-1"
        assert record.processed is True

    async def test_replay_nonexistent(self):
        dlq = DeadLetterQueue()
        record = await dlq.replay("nonexistent")
        assert record is None

    async def test_get_stats(self):
        dlq = DeadLetterQueue()
        await dlq.push("m1", "q1", {}, "err1", "TypeError")
        await dlq.push("m2", "q2", {}, "err2", "ValueError")
        stats = await dlq.get_stats()
        assert stats["total"] == 2
        assert stats["by_queue"]["q1"] == 1
        assert stats["by_error_type"]["TypeError"] == 1

    async def test_clear_all(self):
        dlq = DeadLetterQueue()
        await dlq.push("m1", "q1", {}, "e1")
        await dlq.push("m2", "q2", {}, "e2")
        cleared = await dlq.clear()
        assert cleared == 2
        assert len(await dlq.get_all()) == 0

    async def test_clear_by_queue(self):
        dlq = DeadLetterQueue()
        await dlq.push("m1", "q1", {}, "e1")
        await dlq.push("m2", "q2", {}, "e2")
        cleared = await dlq.clear(queue="q1")
        assert cleared == 1
        remaining = await dlq.get_all()
        assert len(remaining) == 1
        assert remaining[0].queue == "q2"

    async def test_get_all_filter_by_queue(self):
        dlq = DeadLetterQueue()
        await dlq.push("m1", "q1", {}, "e1")
        await dlq.push("m2", "q2", {}, "e2")
        records = await dlq.get_all(queue="q1")
        assert len(records) == 1

    async def test_register_handler(self):
        dlq = DeadLetterQueue()
        handled = []
        dlq.register_handler("test_q", lambda r: handled.append(r.message_id))
        await dlq.push("h1", "test_q", {}, "err")
        assert "h1" in handled

    async def test_singleton(self):
        dlq1 = get_dead_letter_queue()
        dlq2 = get_dead_letter_queue()
        assert dlq1 is dlq2


class TestGracefulShutdown:
    async def test_shutdown_executes_handlers_in_order(self):
        gs = GracefulShutdown()
        order: list[str] = []
        gs.register(ShutdownPhase.PRE_SHUTDOWN, lambda: order.append("pre"))
        gs.register(ShutdownPhase.FLUSH_BUFFERS, lambda: order.append("flush"))
        await gs.shutdown()
        assert order == ["pre", "flush"]

    async def test_is_shutting_down_flag(self):
        gs = GracefulShutdown()
        assert gs.is_shutting_down is False
        await gs.shutdown()
        assert gs.is_shutting_down is True

    async def test_shutdown_idempotent(self):
        gs = GracefulShutdown()
        await gs.shutdown()
        await gs.shutdown()

    async def test_handler_exception_does_not_block(self):
        gs = GracefulShutdown()
        gs.register(ShutdownPhase.PRE_SHUTDOWN, lambda: (_ for _ in ()).throw(ValueError("fail")))
        gs.register(ShutdownPhase.STOP_HANDLERS, lambda: None)
        await gs.shutdown()

    async def test_async_handler(self):
        gs = GracefulShutdown()
        calls = []
        async def handler():
            calls.append("done")
        gs.register(ShutdownPhase.FLUSH_BUFFERS, handler)
        await gs.shutdown()
        assert calls == ["done"]

    async def test_all_phases_executed(self):
        gs = GracefulShutdown()
        phases = set()
        for phase in ShutdownPhase:
            gs.register(phase, lambda p=phase: phases.add(p))
        await gs.shutdown()
        assert phases == set(ShutdownPhase)

    async def test_singleton(self):
        from app.reliability import get_shutdown_handler
        s1 = get_shutdown_handler()
        s2 = get_shutdown_handler()
        assert s1 is s2


class TestBulkhead:
    async def test_execute_basic(self):
        bh = Bulkhead("test_bh", max_concurrent=5)
        result = await bh.execute(lambda: "done")
        assert result == "done"

    async def test_queue_full(self):
        bh = Bulkhead("full_test", max_concurrent=1, queue_size=0)
        sem = getattr(bh, "_semaphore", None)
        if sem:
            await sem.acquire()
        with pytest.raises(BulkheadFullError):
            await bh.execute(lambda: "fast")
        if sem:
            sem.release()

    async def test_async_function(self):
        bh = Bulkhead("async_bh")
        async def work():
            return "async"
        result = await bh.execute(work)
        assert result == "async"

    async def test_get_stats(self):
        bh = Bulkhead("stats")
        stats = await bh.get_stats()
        assert stats["name"] == "stats"
        assert stats["max_concurrent"] == 10

    async def test_singleton(self):
        from app.reliability import get_bulkhead
        b1 = get_bulkhead("singleton_bh")
        b2 = get_bulkhead("singleton_bh")
        assert b1 is b2
