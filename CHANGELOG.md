# Changelog

All notable changes to the **AeroTwin AI Platform** will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

### Added
- Interactive "How AeroTwin AI Works" section in Demo Center with 10-step workflow
- WorkflowCard component with expand/collapse animations (framer-motion)
- Premium modal per step (Overview, Architecture, Live Preview, Technology, Business Value)
- Responsive grid layout (5 columns desktop → 2 tablet → 1 mobile vertical timeline)
- Animated connectors/arrows between workflow cards
- Status badges (Ready/Active/Complete) with color-coded dots
- Reusable Card component (`ui/card.tsx`)
- GitHub issue templates (bug report, feature request, documentation issue)
- Pull request template with checklist
- `.gitattributes` for consistent cross-platform line endings
- SECURITY.md with full security policy
- CODE_OF_CONDUCT.md (Contributor Covenant v2.1)
- Root-level CHANGELOG.md, CONTRIBUTING.md, CODE_OF_CONDUCT.md

### Fixed
- Broken nav link `/dashboard/fleet` → `/predictions/fleet`
- Removed non-existent `/dashboard/admin` route from navigation
- Fixed `/dashboard/settings` → `/settings` in sidebar, header, dropdown
- Fixed 404 quick-link target in `not-found.tsx`
- Fixed demo PDF links → external docs URLs
- Settings "Save Changes" button now functional with form validation + toast
- Settings "Cancel" button now resets form state
- `success`/`warning`/`chart-*` Tailwind colors now properly mapped in both `.light` and `.dark` themes
- DataTable card corners now rounded (`rounded-3xl`)

### Changed
- Sidebar collapses to icon-only on desktop (persisted state)
- Header transparent-on-scroll → glass blur transition
- App-level `loading.tsx`, `error.tsx`, `not-found.tsx` rebuilt with proper UX

---

## [1.0.0-rc1] — 2026-07-31

### Added
- **Complete platform launch**: Frontend (Next.js 15), Backend (FastAPI), AI Agents (Google ADK)
- **9-Stage AI Agent Pipeline**: Weather Intelligence → Mission Planner → Drone Operations → Vision Inspector → Digital Twin → Predictive Maintenance → Safety Compliance → Executive Reporting → Notification
- **Digital Twin Engine**: Live 3D tower models with WebSocket real-time sync
- **Vision AI**: YOLOv8-based defect detection (rust, corrosion, cracks, loose bolts, antenna damage)
- **Prediction Engine**: RUL forecasting with calibrated uncertainty bounds
- **Mission Planner**: Multi-waypoint route planning with geofencing
- **Drone Connectivity**: MAVSDK integration with live telemetry streaming
- **Enterprise Security**: RBAC (6 roles) + ABAC + rate limiting + CSRF + MFA + prompt injection filtering
- **Observability**: OpenTelemetry tracing + Prometheus metrics + Grafana dashboards
- **Multi-Environment**: Terraform IaC for dev/staging/prod on GCP
- **Documentation**: 16+ docs covering architecture, API, deployment, security, testing, MLOps
- **1,098 backend tests** and **77 frontend tests** passing
- **Docker Compose** for local development and production
- **Kubernetes manifests** and **Helm charts** for cloud deployment

### Notes
- Initial open-source release candidate
- Google Builder Series Edition
