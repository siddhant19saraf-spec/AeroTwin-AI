# Release Notes

## Version 1.0.0 — Initial Release

**Release Date**: August 1, 2026

Welcome to AeroTwin AI v1.0.0 — the first public release of our AI-powered
digital twin platform for telecom tower inspection and predictive maintenance.

### What's New

#### AI Agents (Google ADK)
- **Orchestrator Agent** — coordinates the 9-stage inspection agent chain
- **Weather Intelligence** — mission go/no-go from live weather data
- **Mission Planner** — automated inspection mission design
- **Drone Operations** — fleet control and live telemetry
- **Vision Inspector** — YOLOv8-based defect detection across 12 tower defect classes (rust, corrosion, cracks, broken bolts, antenna damage, …)
- **Digital Twin Agent** — real-time twin state management
- **Predictive Maintenance** — health scoring and RUL forecasting with uncertainty
- **Safety Compliance** — automated flight-safety and regulatory checks
- **Executive Reporting** — fleet intelligence summaries
- **Notification Agent** — alert delivery (webhooks, digests)

#### Core Platform
- 20+ REST API endpoint groups (auth, towers, inspections, missions, drones,
  defects, reports, notifications, digital-twins, maintenance, admin, agents,
  vision, twins, predict, orchestration, metrics, camera, audit, executive)
- Digital Twin Engine with real-time state synchronization (WebSocket)
- Prediction Engine (multi-model forecasting ensemble)
- Vision Engine (YOLOv8 + ONNX Runtime, 12 defect classes)
- Mission Planner, drone telemetry fan-out (>1,000 msg/s), camera/media pipeline

#### Security
- RBAC with 6 roles and granular permissions
- ABAC policy engine for attribute-based access control
- Rate limiter (token bucket, per-user/IP/route)
- CSRF protection (double-submit cookie pattern)
- API key authentication for service accounts
- AI security filter (prompt injection detection)
- Token blacklist for JWT revocation
- MFA (TOTP), account lockout, Argon2 password hashing
- Boot-time guard against known-insecure dev secrets in production

#### Reliability
- Circuit Breaker (3-state: Closed → Open → Half-Open)
- Dead Letter Queue (ring buffer, per-queue handlers, replay)
- Bulkhead (semaphore-based isolation)
- Graceful Shutdown (5-phase, 30s timeout)

#### Observability
- OpenTelemetry distributed tracing
- Prometheus metrics (request count, latency histograms, error rates)
- Structured JSON logging (structlog)
- Health check registry (async, with timeout and degradation)
- Alert engine + Grafana dashboards

#### Testing & Quality
- 1,098 backend tests + 77 frontend tests passing (unit, integration, performance)
- Clean lint (ruff), typecheck (tsc), and Next.js build
- 1,000+ concurrent user load testing
- SLO-validated performance benchmarks (telemetry fan-out, coalescing isolation)

#### Infrastructure
- Terraform IaC (5 modules, 3 environments)
- Cloud Run deployment (autoscaling, zero-downtime)
- GKE manifests (optional advanced deployment)
- 3 GitHub Actions workflows (CI, staging deploy, production deploy)
- Canary deployments with auto-rollback
- SBOM generation per build
- Docker Compose stack: postgres, redis, api, celery worker, celery beat, frontend, prometheus, grafana, exporters, OTel collector

#### Documentation
- System architecture docs with Mermaid diagrams
- Full API reference with request/response samples
- Deployment guide (GCP, Docker, local)
- Disaster recovery plan (RTO: 1hr, RPO: 5min)
- Developer guide (standards, branching, conventions)
- 5-minute demo script
- Judge FAQ + submission checklist

### Known Limitations

1. **Single-region primary** — Cross-region DR requires manual failover
   (automation planned for v1.1)
2. **ONNX CPU fallback** — GPU inference requires NVIDIA CUDA 12+
3. **Max 10,000 queue depth** — Redis-based task queue (planned upgrade to
   Pub/Sub for v2.0)
4. **English-only UI** — Localization planned for v1.2
5. **PDF reports only** — HTML/email report formats planned for v1.1
6. **No mobile app** — React Native app planned for v2.0

### Future Enhancements

| Feature | Target Version |
|---------|---------------|
| Multi-cloud DR (AWS) | v1.1 |
| SOC 2 certification | v1.1 |
| HTML + email reports | v1.1 |
| Mobile app (React Native) | v2.0 |
| Real-time edge inference | v2.0 |
| Autonomous drone integration | v2.0 |
| Fleet-wide optimization (100+ towers) | v2.0 |
| i18n / l10n (5 languages) | v1.2 |

### Changelog

See [CHANGELOG.md](CHANGELOG.md) for the full changelog.
