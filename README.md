# AeroTwin AI

> **AI-Powered Digital Twin Platform for Telecom Tower Inspection & Predictive Maintenance**

[![Python 3.12](https://img.shields.io/badge/python-3.12-blue)](https://www.python.org/)
[![Next.js 15](https://img.shields.io/badge/next.js-15-black)](https://nextjs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688)](https://fastapi.tiangolo.com/)
[![Google ADK](https://img.shields.io/badge/Google%20ADK-0.3.0-4285F4)](https://google.golang.org/adk)
[![Tests](https://img.shields.io/badge/tests-1098%20backend%20%2F%2077%20frontend-brightgreen)](#testing)

---

## Problem Statement

Telecom tower maintenance is **inefficient and expensive**. Traditional approaches rely on:

- **Reactive maintenance** — fix after failure (costly downtime for carriers)
- **Manual inspections** — rope-access engineers, $5K+ per tower per visit
- **Siloed data** — imagery, telemetry, weather, and asset records never combined
- **Delayed decisions** — weeks from inspection to repair order

**Result**: preventable structural failures, safety risk, and lost revenue for every tower operator.

---

## Solution

**AeroTwin AI** is a multi-agent AI platform that creates a **living digital twin** of every telecom tower. The system:

1. **Ingests** drone imagery, tower telemetry, weather, and fleet data
2. **Detects** structural defects (rust, corrosion, cracks, broken bolts, antenna damage, …) with computer vision
3. **Predicts** health scores and remaining useful life with uncertainty bounds
4. **Coordinates** a 9-stage specialized agent pipeline (Weather Intelligence → Mission Planner → Drone Operations → Vision Inspector → Digital Twin → Predictive Maintenance → Safety Compliance → Executive Reporting → Notification) using Google ADK
5. **Recommends** prioritized maintenance actions with cost-benefit analysis

---

## Architecture

```mermaid
graph TB
    subgraph "Data Sources"
        A[Drone Imagery]
        B[Tower Telemetry]
        C[Weather API]
        D[Fleet & Asset Records]
    end

    subgraph "Ingestion Layer"
        E[API Gateway<br/>FastAPI/Uvicorn]
        F[Worker Pool<br/>Celery/Redis]
        G[Task Queue<br/>Redis]
    end

    subgraph "AI Agent Pipeline (Google ADK)"
        H[Orchestrator]
        I1[Weather Intelligence]
        I2[Mission Planner]
        I3[Drone Operations]
        I4[Vision Inspector]
        I5[Digital Twin]
        I6[Predictive Maintenance]
        I7[Safety Compliance]
        I8[Executive Reporting]
        I9[Notification]
    end

    subgraph "Core Platform"
        M[Digital Twin Engine]
        N[Prediction Engine]
        O[Vision Engine<br/>YOLOv8]
        P[Security Layer<br/>RBAC/ABAC/Rate Limiter]
        Q[Reliability Layer<br/>Circuit Breaker/DLQ/Bulkhead]
        R[Observability Layer<br/>Metrics/Tracing/Health]
    end

    subgraph "Storage"
        S[(PostgreSQL<br/>PostGIS)]
        T[(Redis)]
        U[(GCS<br/>Models/Media/Reports)]
    end

    subgraph "Frontend"
        V[Next.js 15<br/>Dashboard]
        W[Digital Twin<br/>State Viewer]
        X[Mission Planner<br/>Charts & Reports]
    end

    A --> E
    B --> E
    C --> E
    D --> E
    E --> F
    F --> G
    G --> H

    H --> I1 --> I2 --> I3 --> I4 --> I5 --> I6 --> I7 --> I8 --> I9

    I4 --> O
    I5 --> M
    I6 --> N

    M --> S
    N --> S
    O --> S
    M <--> T
    N <--> T

    S --> V
    S --> W
    S --> X

    subgraph "Infrastructure (GCP)"
        Y[Cloud Run<br/>Serverless Containers]
        Z[Cloud SQL<br/>Managed PostgreSQL]
        AA[Memorystore<br/>Managed Redis]
        AB[GCS<br/>Object Storage]
        AC[Cloud Monitoring<br/>Observability]
    end

    F --> Y
    E --> Y
    V --> Y
    S --> Z
    T --> AA
    U --> AB
    R --> AC
```

---

## Technology Stack

| Category | Technology | Purpose |
|----------|-----------|---------|
| **Runtime** | Python 3.12+, FastAPI, Uvicorn | High-performance async API server |
| **AI Agents** | Google ADK | 9-stage agent orchestration & tool use |
| **Computer Vision** | PyTorch, Ultralytics YOLOv8, ONNX Runtime | Defect detection & classification |
| **Digital Twin** | Custom twin engine, WebSocket | State sync & health simulation |
| **Predictive ML** | Time-series & ML ensemble | Health scoring with uncertainty |
| **Frontend** | Next.js 15, React, TypeScript | Dashboard, mission planner, analytics |
| **Database** | PostgreSQL 16 (PostGIS, Cloud SQL) | Primary data store |
| **Cache / Queue** | Redis 7 (Memorystore) | Task queue & real-time state |
| **Workers** | Celery + Celery Beat | Async inspections, reports, cleanup |
| **Infrastructure** | Terraform, Cloud Run, GKE | IaC & serverless compute |
| **CI/CD** | GitHub Actions, Cloud Build | Automated pipeline |
| **Monitoring** | Prometheus, Grafana, OpenTelemetry | Observability & alerting |
| **Security** | Cloud Armor, IAM, Secret Manager | Enterprise security |

---

## Key Features

### AI Agent Collaboration (Google ADK)
A 9-stage agent chain coordinates inspection workflows: weather intelligence, mission planning, drone operations, vision inspection, digital-twin sync, predictive maintenance, safety compliance, executive reporting, and notification delivery — each with dedicated tools and shared context.

### Digital Twin Engine
Every inspection, prediction, and sensor reading updates the tower's digital twin. Engineers explore defects and health state on a virtual tower before scheduling repairs.

### Vision Engine
YOLOv8-based defect detection over drone imagery: rust, corrosion, cracks, broken/loose bolts, bent members, damaged antennas, cable damage, missing components, paint failure, bird nests, and vegetation encroachment.

### Prediction Engine
Multi-model forecasting produces health scores, risk levels, and remaining-useful-life estimates with calibrated uncertainty bounds for every tower.

### Mission Planner & Drone Operations
Plan missions, manage drone fleets, stream live telemetry over WebSockets, and execute fully automated inspection workflows.

### Enterprise Security
Role-based access control (super_admin → admin → operations_manager → field_engineer → inspector → viewer), ABAC policies, rate limiting, API key authentication, CSRF protection, MFA, account lockout, and AI prompt-injection filtering.

### Production Reliability
Circuit breaker (3-state), dead letter queue (ring buffer), bulkhead isolation, graceful shutdown (5-phase), and comprehensive health checks.

### Observability
Distributed tracing (OpenTelemetry), Prometheus metrics, structured JSON logging, alert engine, and Grafana dashboards.

### Multi-Environment Deployment
Terraform IaC for dev/staging/prod on GCP with Cloud Run (primary) or GKE (advanced). Zero-downtime rolling updates with automated rollback.

---

## Folder Structure

```
aerotwin-ai/
├── backend/                # Backend application (Python/FastAPI)
│   ├── app/
│   │   ├── agents/         # Google ADK agents (9-stage pipeline)
│   │   ├── api/            # FastAPI route handlers (/api/v1)
│   │   ├── auth/           # JWT, password hashing, sessions
│   │   ├── camera/         # Camera & media pipeline
│   │   ├── drone/          # Drone connection, telemetry (MAVSDK)
│   │   ├── vision/         # YOLOv8 inspection engine
│   │   ├── twin/           # Digital twin engine
│   │   ├── predict/        # Predictive maintenance engine
│   │   ├── orchestration/  # Workflow orchestration
│   │   ├── workers/        # Celery workers & beat schedule
│   │   ├── observability/  # Tracing, logs, alerts, Prometheus
│   │   ├── security/       # RBAC, ABAC, rate limiter, CSRF, MFA
│   │   ├── reliability/    # Circuit breaker, DLQ, bulkhead
│   │   └── middleware/     # Auth, logging, timing, security headers
│   ├── alembic/            # Database migrations
│   ├── tests/              # 1098 backend tests (unit/integration/perf)
│   └── scripts/            # Utilities (e.g., create_admin.py)
├── frontend/               # Next.js 15 dashboard
│   └── src/
│       ├── app/            # Pages & routing
│       ├── components/     # Reusable UI components
│       ├── hooks/          # React hooks (auth, notifications, …)
│       ├── lib/            # API client & utilities
│       └── stores/         # Zustand state stores
├── infrastructure/         # Operations
│   ├── docker/             # Docker Compose files
│   ├── k8s/                # Kubernetes manifests
│   ├── terraform/          # Terraform IaC modules
│   ├── prometheus/         # Prometheus config & alerts
│   ├── grafana/            # Grafana dashboards
│   ├── otel/               # OpenTelemetry collector
│   └── scripts/            # DR, backup, restore scripts
├── docs/                   # Documentation
├── examples/               # Example code & API usage
├── shared/                 # Shared schemas/contracts
├── assets/                 # Images, datasets, demo media
└── .github/workflows/      # CI/CD pipelines
```

---

## Quick Start

### Prerequisites

- Python 3.12+
- Node.js 20+
- Docker & Docker Compose (recommended for Postgres/Redis)

### Option A: Docker (recommended)

```bash
# Full stack (postgres, redis, api, worker, beat, frontend, monitoring)
docker compose -f infrastructure/docker/docker-compose.yml up --build

# Add the OpenTelemetry collector + 30-day Prometheus retention
docker compose -f infrastructure/docker/docker-compose.yml \
  -f infrastructure/docker/docker-compose.monitoring.yml up
```

- Frontend: http://localhost:3000
- API docs (dev): http://localhost:8000/docs
- Prometheus: http://localhost:9090 · Grafana: http://localhost:3001 (admin/aerotwin)

### Option B: Local development

```bash
# 1. Start infrastructure (Postgres + Redis)
docker compose -f infrastructure/docker/docker-compose.yml up -d postgres redis

# 2. Backend
cd backend
python -m venv .venv && .venv\Scripts\activate   # Windows
# or: source .venv/bin/activate                  # macOS/Linux
pip install -r requirements.txt
cp ../.env.example .env                          # customize as needed

# 3. Migrations + seed a demo admin
alembic upgrade head
python scripts/create_admin.py                   # admin@aerotwin.ai / AeroTwin@2026!

# 4. Start the API
uvicorn app.main:app --reload --port 8000

# 5. Frontend (separate terminal)
cd ../frontend
npm install
npm run dev
```

Open http://localhost:3000 and log in with `admin@aerotwin.ai` / `AeroTwin@2026!`.
(You can also register a new account at the login screen — `POST /api/v1/auth/register`.)

---

## Testing

```bash
# Backend: full suite (unit + integration + performance)
cd backend
python -m pytest tests -q

# Frontend: unit + component tests
cd frontend
npx vitest run

# Static checks
cd backend && python -m ruff check app      # lint
cd frontend && npx tsc --noEmit && npx next lint

# Production build verification
cd frontend && npm run build
```

Current status: **1098 backend tests** and **77 frontend tests** passing, clean `ruff`, `tsc`, and `next lint` runs, and a successful `next build`.

---

## Performance

| Metric | Measured | SLO |
|--------|----------|-----|
| API request latency | sub-10ms p50 on healthy paths | < 500ms p95 |
| WebSocket telemetry fan-out | > 1,000 client-msg/s sustained | 1,000 msg/s |
| Coalesced broadcast hot path | < 0.5s per 50-broadcast burst | 0.5s bound |
| Vision inference | real-time on drone imagery | < 1s |
| Health score / prediction horizon | 90-day horizon | 30+ days |

---

## Security

- **Authentication**: JWT (access + refresh with rotation), API keys, Google Sign-In
- **Authorization**: RBAC (6 roles) + ABAC policies
- **Rate Limiting**: per-user, per-route, per-IP (Redis-backed)
- **CSRF**: double-submit cookie pattern
- **Account Security**: Argon2 hashing, MFA (TOTP), lockout, session limits, token blacklist
- **AI Security**: prompt-injection filtering + input validation
- **Infrastructure**: Cloud Armor WAF, IAM least-privilege, Secret Manager, boot-time guard against known-insecure dev secrets in production

---

## Roadmap

| Quarter | Milestone |
|---------|-----------|
| Q3 2026 | Production launch with first tower operators |
| Q4 2026 | Multi-cloud DR, SOC 2 certification |
| Q1 2027 | Fleet-wide optimization (100+ tower coordination) |
| Q2 2027 | Autonomous drone integration, real-time edge inference |

---

## Contributing

See [CONTRIBUTING.md](docs/guide/CONTRIBUTING.md) for detailed guidelines.

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit with conventional commits
4. Push and open a Pull Request

---

## License

Distributed under the **Apache License 2.0**. See [LICENSE](LICENSE) for details.

---

<p align="center">
  <sub>Built with Google ADK · FastAPI · Next.js — AeroTwin Team</sub>
</p>
