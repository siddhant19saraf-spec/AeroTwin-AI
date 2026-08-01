"""Performance benchmarks for AeroTwin AI.

These tests measure response times and verify they meet SLO targets.
Run with: pytest tests/performance/ --benchmark-only
"""

import time
import uuid

import pytest
from httpx import AsyncClient

BENCHMARK_SLO_MS = {
    "health": 100,
    "list_towers": 500,
    "list_inspections": 500,
    "predict_health": 1000,
}

BENCHMARK_RESULTS: dict[str, list[float]] = {}


@pytest.mark.asyncio
@pytest.mark.benchmark
async def test_benchmark_health_endpoint(client: AsyncClient):
    durations = []
    for _ in range(50):
        start = time.perf_counter()
        response = await client.get("/api/v1/health/live")
        durations.append((time.perf_counter() - start) * 1000)
        assert response.status_code == 200
    _record("health", durations)


@pytest.mark.asyncio
@pytest.mark.benchmark
async def test_benchmark_list_towers(client: AsyncClient):
    durations = []
    for _ in range(20):
        start = time.perf_counter()
        response = await client.get("/api/v1/towers/")
        durations.append((time.perf_counter() - start) * 1000)
        assert response.status_code in (200, 401)
    _record("list_towers", durations)


@pytest.mark.asyncio
@pytest.mark.benchmark
async def test_benchmark_list_inspections(client: AsyncClient):
    durations = []
    for _ in range(20):
        start = time.perf_counter()
        response = await client.get("/api/v1/inspections/")
        durations.append((time.perf_counter() - start) * 1000)
        assert response.status_code in (200, 401)
    _record("list_inspections", durations)


@pytest.mark.asyncio
@pytest.mark.benchmark
async def test_benchmark_predict_health(client: AsyncClient):
    durations = []
    for _ in range(10):
        start = time.perf_counter()
        response = await client.post(
            "/api/v1/predict/health",
            json={
                "tower_id": str(uuid.uuid4()),
                "features": {"age": 10, "defect_count": 2},
            },
        )
        durations.append((time.perf_counter() - start) * 1000)
    _record("predict_health", durations)


def _record(name: str, durations: list[float]) -> None:
    BENCHMARK_RESULTS[name] = durations
    avg = sum(durations) / len(durations)
    p95 = sorted(durations)[int(len(durations) * 0.95)]
    slo = BENCHMARK_SLO_MS.get(name, float("inf"))
    print(f"\n  [{name}] avg={avg:.1f}ms  p95={p95:.1f}ms  slo={slo}ms")
    assert avg < slo, f"{name}: avg {avg:.1f}ms exceeds SLO {slo}ms"


@pytest.mark.benchmark
def test_print_benchmark_summary():
    import json
    print("\n\n=== Benchmark Summary ===")
    print(json.dumps(
        {
            name: {
                "avg_ms": round(sum(d) / len(d), 1),
                "p95_ms": round(sorted(d)[int(len(d) * 0.95)], 1),
                "slo_ms": BENCHMARK_SLO_MS.get(name),
            }
            for name, d in BENCHMARK_RESULTS.items()
        },
        indent=2,
    ))
