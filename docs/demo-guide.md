# Demo Guide

A complete guide to experiencing the AeroTwin AI Demo Center.

> **No setup required** — the demo runs with `NEXT_PUBLIC_DEMO_MODE=true` and includes simulated data.

---

## Table of Contents

- [Quick Start](#quick-start)
- [Demo Credentials](#demo-credentials)
- [Demo Sections](#demo-sections)
- [Demo Mode Explained](#demo-mode-explained)

---

## Quick Start

### Option A: Full Stack (Docker — Recommended)

```bash
# Start everything with Docker Compose
docker compose -f infrastructure/docker/docker-compose.yml up -d --build

# Services start automatically in demo mode
# Frontend:  http://localhost:3000
# Backend:   http://localhost:8000 (with mock data)
# Grafana:   http://localhost:3001 (admin/aerotwin)
# Prometheus: http://localhost:9090
```

### Option B: Frontend Only (Demo Mode)

```bash
# Frontend runs in demo mode without a backend
cd frontend
npm install
npm run dev

# Open http://localhost:3000
```

---

## Demo Credentials

| Field | Value |
|-------|-------|
| **Email** | `admin@aerotwin.ai` |
| **Password** | `AeroTwin@2026!` |

These credentials work in **both** demo mode and when connected to a running backend with seeded data.

---

## Live Demo URL

> **Production demo**: [https://demo.aerotwin.ai](https://demo.aerotwin.ai)

(If the link doesn't work, use the local setup above.)

---

## Demo Sections

The Demo Center (`/demo`) is a single-page experience showcasing the full AeroTwin AI workflow. Navigate using the sidebar or scroll sections.

### 1. Hero Banner

The hero introduces the platform with a live drone feed preview and key stats.

### 2. System Status

Real-time system metrics with animated counters:

| Metric | Value |
|--------|-------|
| Connected Drones | 24 |
| Towers Monitored | 342 |
| System Health | 99.4% |
| AI Agents Running | 7 |
| Active Missions | 2 |

### 3. Platform Tour

Interactive guided tour highlighting 8 key capabilities.

### 4. Live Drone Simulation

A real-time simulated drone inspection with:

- Animated drone flying on an SVG map
- Simulated telemetry (altitude, speed, battery, GPS)
- Mission timeline with waypoint progression

### 5. Mission Planner Timeline

A 6-event mission timeline showing the inspection lifecycle from takeoff to landing.

### 6. AI Agents

7 cards representing the Google ADK agent pipeline:

1. **Mission Agent** — Flight operations orchestration
2. **Vision Agent** — Defect detection & classification
3. **Prediction Agent** — RUL & failure forecasting
4. **Digital Twin Agent** — Twin synchronization
5. **Safety Agent** — Compliance & geofence monitoring
6. **Fleet Agent** — Drone battery & scheduling
7. **Notification Agent** — Alert delivery

### 7. Live Telemetry

4 real-time charts showing altitude, battery, speed, and GPS signal over time.

### 8. Digital Twin

3D visualization of a telecom tower with:

- Health score (87.3%)
- Predicted health (82.1%)
- 4 identified findings (structural crack, corrosion, loose antenna, cable wear)
- Historical health trend

### 9. Predictive Maintenance

RUL and failure probability estimates:

- **Risk Score**: 72
- **RUL**: 186 days
- **Failure Probability**: 34.8%
- **Confidence**: 94%
- 4 component-level predictions with recommended actions

### 10. Architecture

Interactive diagram showing the 8-stage AI pipeline flow:

Drone Fleet → Mission Planner → Telemetry Gateway → FastAPI Core → Google ADK Agents → Vision AI → Digital Twin Engine → Analytics & Dashboard

### 11. Tech Stack

Visual cards for 12 technologies: ADK, Gemini, Vertex AI, FastAPI, Next.js, PostgreSQL, Redis, Docker, OpenCV, YOLO, MAVSDK, PX4.

### 12. Media

Background videos and images showcasing the platform.

### 13. How It Works

Interactive 10-step workflow with clickable cards explaining the full lifecycle from mission planning to work order completion.

---

## Demo Mode Explained

The demo mode (`NEXT_PUBLIC_DEMO_MODE=true`) provides a complete experience **without requiring a backend**. Here's what it simulates:

| Feature | Demo Mode | Production Mode |
|---------|-----------|-----------------|
| Auth | Auto-login (demo-token) | JWT authentication |
| Towers | Simulated data | Live DB queries |
| Drones | Simulated telemetry | MAVSDK connection |
| Vision | Simulated findings | YOLOv8 inference |
| AI Agents | Simulated responses | Live Google ADK agents |
| Notifications | Simulated alerts | Real WebSocket streams |
| Reports | Simulated data | Generated from real analysis |

### Enabling Demo Mode

The flag `NEXT_PUBLIC_DEMO_MODE=true` is set in `frontend/.env.local`. The `api-client.ts` intercepts all API calls and returns mock data with slight randomization to simulate real-time updates.

### Key Demo API Responses

```json
// GET /api/v1/drones
{
  "drones": [
    {
      "id": "D-07",
      "name": "Inspectors Eye",
      "status": "inspection",
      "battery": 76,
      "altitude": 84,
      "speed": 11.4,
      "lat": 28.6139,
      "lng": 77.2090,
      "heading": 274
    }
  ]
}

// GET /api/v1/towers
{
  "towers": [
    {
      "id": "TWR-001",
      "name": "Tower A-127",
      "lat": 28.6139,
      "lng": 77.2090,
      "health": 87.3,
      "predicted": 82.1,
      "findings": 4
    }
  ]
}
```

---

## Screenshots

| Section | Screenshot |
|---------|-----------|
| Login | `assets/screenshots/login.png` |
| Dashboard | `assets/screenshots/dashboard.png` |
| Mission Planner | `assets/screenshots/mission-planner.png` |
| Telemetry | `assets/screenshots/telemetry.png` |
| Digital Twin | `assets/screenshots/digital-twin.png` |
| Vision AI | `assets/screenshots/vision-ai.png` |
| Predictive Maintenance | `assets/screenshots/predictive-maintenance.png` |
| Reports | `assets/screenshots/reports.png` |
| Demo Center | `assets/screenshots/demo-center.png` |

---

## What to Expect

| Interaction | Result |
|-------------|--------|
| Click any tower on the map | Opens tower detail modal |
| Click a drone | Shows live telemetry panel |
| Click an AI agent card | Shows agent details and confidence |
| Click a finding | Opens defect detail view |
| Click "Run Prediction" | Triggers simulated RUL calculation |
| Click "Generate Report" | Shows report preview modal |

---

## Troubleshooting Demo Mode

| Issue | Solution |
|-------|----------|
| Blank page | Check console for errors. Ensure `.env.local` has `NEXT_PUBLIC_DEMO_MODE=true` |
| Stale data | Refresh the page |
| Map not loading | Check `NEXT_PUBLIC_GOOGLE_MAPS_API_KEY` |
| Animations not smooth | Reduce browser tab count; demo uses real-time simulation |

---

For support, open a [GitHub issue](https://github.com/siddhant19saraf-spec/AeroTwin-AI/issues) or contact **demo@aerotwin.ai**.
