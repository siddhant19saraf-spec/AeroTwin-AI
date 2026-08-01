# AeroTwin AI — Testing Strategy

## Testing Pyramid

```
        ╱──────────────╲
       ╱    E2E (5%)    ╲
      ╱──────────────────╲
     ╱  Integration (20%) ╲
    ╱──────────────────────╲
   ╱    Component (25%)     ╲
  ╱──────────────────────────╲
 ╱     Unit Tests (50%)       ╲
╱──────────────────────────────╲
```

## Coverage Targets

| Layer | Coverage | Target |
|-------|----------|--------|
| Unit | 90%+ lines | All modules |
| Integration | 80%+ lines | All API endpoints |
| E2E | Critical paths | Auth, inspections, predictions |
| Frontend | 80% lines, 75% functions | All components |

## Test Categories

### Unit Tests (`tests/unit/`)
- Models, enums, schemas
- Security (RBAC, ABAC, rate limiting, etc.)
- Predict engine, twin engine, vision engine
- Reliability (circuit breaker, DLQ, bulkhead)
- Observability (health, tracing, metrics)

### API Integration Tests (`tests/integration/`)
- Every FastAPI endpoint
- Auth flows (login, register, refresh, logout)
- CRUD for all resources
- Error responses (404, 422, 401, 403)
- Edge cases (invalid UUIDs, empty payloads)

### Performance Tests (`tests/performance/`)
- Response time benchmarks
- DB query count verification
- SLO validation

### Load Tests (`tests/load/`)
- Locust scenarios for all user types
- 1000 concurrent users
- 500 concurrent inspections
- 100 simultaneous workflows

## CI/CD Integration

All tests run in `.github/workflows/ci.yml`:
- `backend-test`: pytest with 80% coverage
- `frontend-test`: vitest with 80% coverage
- Load tests run on staging before production deploy

## Test Fixtures

Shared fixtures in `tests/conftest.py`:
- `db_session`: In-memory SQLite for each test
- `client`: FastAPI TestClient with DB override
- Security fixtures (rate limiter, monitor, etc.)
