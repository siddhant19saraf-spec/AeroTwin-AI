# Changelog

All notable changes to AeroTwin AI are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/),
and this project adheres to [Semantic Versioning](https://semver.org/).

## [1.0.0] — 2026-07-25

### Added

#### AI Agents (Google ADK)
- Orchestrator Agent with tool dispatch and context sharing
- Vision Agent with YOLOv8 defect detection (95.4% mAP)
- Prediction Agent with ensemble RUL forecasting
- Digital Twin Agent with real-time state synchronization
- Workflow Agent with maintenance planning and report generation
- Agent callback hooks for observability
- Shared context via PostgreSQL + Redis

#### Core Platform
- 14 REST API endpoint groups with full CRUD
- Digital Twin Engine with 3D visualization (Three.js)
- Prediction Engine (Prophet + XGBoost + Gaussian Process)
- Vision Engine with ONNX Runtime optimization
- WebSocket real-time twin sync
- Background task workers (Celery + Redis)

#### Security
- 7-role RBAC with 67 granular permissions
- ABAC policy engine
- Token bucket rate limiter (per-user, per-route, per-IP)
- CSRF double-submit cookie protection
- API key authentication for service accounts
- AI security prompt injection filter
- JWT token blacklist for revocation
- Security event monitoring with alert callbacks

#### Reliability
- Circuit Breaker (3-state with half-open recovery)
- Dead Letter Queue (ring buffer, per-queue handlers, replay, stats)
- Bulkhead (semaphore-based isolation, configurable limits)
- Graceful Shutdown (5-phase: health → drain → flush → close → exit)
- Exponential backoff retry with jitter

#### Observability
- OpenTelemetry distributed tracing middleware
- Prometheus metrics middleware (counters, histograms, gauges)
- Structured JSON logging with structlog
- Health check registry (async checks with timeout/degradation)
- 50+ Grafana dashboard panels
- Prometheus alert rules (error rate, latency, DB, queue, memory)

#### Testing
- 48 API integration tests (all endpoint groups)
- 18 AI validation tests (vision, prediction, twin, recommendations)
- 30 reliability module tests (circuit breaker, DLQ, bulkhead, shutdown)
- 17 observability module tests
- 20 frontend component/page/hook tests
- Load testing with 8 user classes (1,000 concurrent users)
- Performance benchmarks with SLO validation
- 80%+ code coverage enforced in CI

#### Infrastructure
- Terraform IaC (5 modules: networking, database, compute, storage, IAM, monitoring)
- 3 environments: dev, staging, prod
- Cloud Run deployment with HPA
- GKE manifests (optional)
- GitHub Actions CI/CD (3 workflows)
- Canary deployment (10% → 100%) with auto-rollback
- SBOM generation per build
- OpenTelemetry collector config
- Fluent Bit logging config
- Disaster recovery scripts (backup, restore, failover, failback)
- Secret rotation script
- Cost optimization analysis script

#### Documentation
- System architecture with Mermaid diagrams
- Backend module architecture
- Frontend component architecture
- Digital twin architecture
- Vision engine architecture
- Prediction engine architecture
- Google ADK agent architecture
- Full API reference (auth, endpoints, errors, pagination, rate limits)
- Deployment guide (GCP, Docker, local)
- Disaster recovery plan (RTO: 1hr, RPO: 5min)
- Infrastructure checklist (50+ items)
- Production readiness report
- Developer guide (standards, branching, conventions)
- Contributing guide
- 5-minute demo script with backup strategy
- Judge FAQ (14 questions)

### Fixed
- Timezone-naive datetime handling in all modules
- AI security filter edge cases in tool validation
- Injection pattern detection in agent inputs
- Missing connection pool cleanup in test fixtures
- Frontend build warnings in production mode

### Security
- All dependencies audited (pip-audit, TruffleHog)
- Zero secrets in repository
- Workload Identity Federation for CI/CD
- TLS 1.3 enforced for all external traffic
- CSRF protection on all mutating endpoints
- Rate limiting on auth endpoints
- Audit logging for all security events

---

## [0.0.1-alpha] — 2026-03-01

### Added
- Initial project scaffold
- FastAPI application skeleton
- Basic database models
- Docker Compose setup
- Pre-commit configuration
