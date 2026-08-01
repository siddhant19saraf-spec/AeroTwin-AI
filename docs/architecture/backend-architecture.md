# Backend Architecture

## Overview

The AeroTwin backend is a **modular FastAPI application** following clean architecture principles. It is organized into domain-centric modules with strict dependency rules.

## Module Map

```
app/
├── main.py                 # Application entry point & middleware wiring
├── logging_config.py       # Structured JSON logging (structlog)
├── agents/                 # Google ADK agent definitions
│   ├── orchestrator.py     # Main orchestrator agent
│   ├── vision_agent.py     # Computer vision specialist
│   ├── prediction_agent.py # RUL forecasting specialist
│   ├── digital_twin_agent.py # Digital twin state manager
│   └── workflow_agent.py   # Maintenance planner
├── api/                    # FastAPI route handlers
│   ├── routes/             # Per-domain route modules
│   │   ├── auth.py         # Login, register, refresh, logout
│   │   ├── towers.py       # CRUD + status + health
│   │   ├── inspections.py  # Upload, process, results
│   │   ├── missions.py     # Schedule, assign, track
│   │   ├── defects.py      # CRUD + severity + classification
│   │   ├── predictions.py  # RUL, anomaly, degradation
│   │   ├── digital_twins.py# Sync, state, simulate
│   │   ├── reports.py      # Generate, export, templates
│   │   ├── notifications.py# Create, list, mark read
│   │   ├── admin.py        # Admin operations
│   │   └── health.py       # Liveness + readiness + deps
│   ├── dependencies.py     # Dependency injection (auth, DB, rate limit)
│   └── errors.py           # Exception handlers & error codes
├── core/                   # Domain models & business logic
│   ├── models/             # SQLAlchemy ORM models
│   │   ├── user.py         # User + roles + permissions
│   │   ├── tower.py        # tower + location + specs
│   │   ├── inspection.py   # Inspection records + results
│   │   ├── mission.py      # Drone mission planning
│   │   ├── defect.py       # Detected defects + classifications
│   │   ├── prediction.py   # RUL, anomaly, degradation
│   │   ├── digital_twin.py # Twin state + history
│   │   ├── report.py       # Generated reports
│   │   ├── notification.py # Alerts + messages
│   │   └── audit_log.py    # Security audit trail
│   ├── schemas/            # Pydantic request/response schemas
│   ├── enums.py            # Shared enumerations
│   └── exceptions.py       # Domain exceptions
├── digital_twin/           # Digital twin engine
│   ├── engine.py           # Sync, simulate, reconcile
│   ├── models.py           # Twin state machine
│   └── sync.py             # Real-time state synchronization
├── ml/                     # Machine learning
│   ├── vision/             # Computer vision pipeline
│   │   ├── detector.py     # YOLOv8 inference
│   │   ├── preprocess.py   # Image preprocessing
│   │   └── postprocess.py  # Result formatting
│   ├── prediction/         # RUL forecasting
│   │   ├── ensemble.py     # Model ensemble orchestrator
│   │   ├── prophet_model.py
│   │   ├── xgboost_model.py
│   │   └── gp_model.py     # Gaussian Process with uncertainty
│   └── training/           # Training scripts
├── observability/          # Observability infrastructure
│   ├── tracing.py          # OpenTelemetry tracing middleware
│   ├── metrics.py          # Prometheus metrics
│   ├── health.py           # Health check registry
│   └── logging.py          # Structured logging setup
├── reliability/            # Production reliability
│   ├── circuit_breaker.py  # 3-state circuit breaker
│   ├── dead_letter_queue.py# Ring buffer DLQ
│   ├── bulkhead.py         # Semaphore isolation
│   └── graceful_shutdown.py# 5-phase shutdown
├── security/               # Enterprise security
│   ├── auth.py             # JWT + OAuth2 password flow
│   ├── rbac.py             # Role-based access control
│   ├── abac.py             # Attribute-based policies
│   ├── rate_limiter.py     # Token bucket rate limiter
│   ├── csrf.py             # CSRF protection
│   ├── api_key.py          # API key authentication
│   ├── ai_security.py      # Prompt injection filter
│   └── token_blacklist.py  # JWT revocation
└── workers/                # Celery background tasks
    ├── tasks.py            # Task definitions
    └── celery_app.py       # Celery configuration
```

## Middleware Stack (order in main.py)

```python
1. TraceMiddleware     # OpenTelemetry span creation
2. MetricsMiddleware   # Request counting + latency
3. CORSMiddleware      # CORS headers
4. SecurityMiddleware  # CSRF + rate limit
5. SessionMiddleware   # Session management
6. AuthMiddleware      # JWT verification
7. Router             # Route dispatch
```

## Dependency Graph

```mermaid
graph TD
    main --> logging_config
    main --> api
    main --> observability
    main --> reliability

    api --> dependencies
    api --> routes

    routes --> core
    routes --> agents
    routes --> digital_twin
    routes --> ml

    agents --> core
    agents --> ml
    agents --> digital_twin

    ml --> core
    digital_twin --> core

    dependencies --> security
    reliability --> core
    observability --> core
```

## Error Handling Strategy

- **Domain exceptions** → HTTP 4xx with structured error body
- **Unexpected errors** → HTTP 500 with request ID (no stack in production)
- **Validation errors** → Pydantic `ValidationError` → 422 with field-level details
- **Rate limit exceeded** → HTTP 429 with retry-after header
- **Auth failures** → HTTP 401/403 with specific error codes

All errors include: `request_id`, `code`, `message`, and optional `details` array.
