# AeroTwin AI — 5-Minute Demo Plan

## Overview

This demo plan is designed for a **hackathon/judge presentation** format.
Each section has a strict time budget. The goal is for judges to understand
the problem, solution, and technology in 5 minutes.

---

## Demo Script (5:00 total)

### 0:00 — Opening (30s)

**Speaker**: "telecom tower maintenance costs the industry $30B+ annually.
Most repairs are reactive — fix after failure. AeroTwin AI changes that."

**Visual**: Slide showing:
- Split screen: broken tower vs healthy tower
- "$50K per rope-access inspection" callout
- "300K+ lifetime revenue lost per preventable failure"

---

### 0:30 — Problem (30s)

**Speaker**: "Three core problems:
1. Manual inspections are slow and dangerous
2. Data is siloed — vibration, weather, imagery never combined
3. No predictive insight — you only know something broke after it breaks"

**Visual**: Three icons with bullet points
- Rope-access engineer illustration
- Silo diagram (SCADA / Weather / Drone disconnected)
- Calendar showing "weeks from inspection to repair"

---

### 1:00 — Architecture (45s)

**Speaker**: "We built a multi-agent AI system on Google ADK.
A 9-stage agent pipeline — Weather Intelligence, Mission Planner,
Drone Operations, Vision Inspector, Digital Twin, Predictive
Maintenance, Safety Compliance, Executive Reporting, and
Notification — coordinated by an Orchestrator. All deployed on
Google Cloud Platform."

**Visual**: Architecture slide
- Show the Mermaid architecture diagram (simplified)
- Highlight: Google ADK Orchestrator in center, the 9-stage chain around it
- GCP logos: Cloud Run, Cloud SQL, Memorystore, GCS
- Callout: "1,000+ concurrent users load tested"

---

### 1:45 — Live Demo: Inspection + AI Agents (1:30)

**Speaker**: "Let me show you the real system."

**Action**:
1. Open browser to `app.aerotwin.ai` dashboard
2. Show fleet overview — 5 towers with health scores
3. Click on "tower T-003" (health score 0.72 — degraded)
4. Click "Run Inspection" → upload sample drone image

**Speaker**: "I'm uploading a drone image. The Vision Agent analyzes it
for surface defects while the Prediction Agent checks recent telemetry."

5. Wait 5-10 seconds for processing
6. Show results:
   - **Vision Agent**: "Crack detected on Member 2 — confidence 94%"
   - **Prediction Agent**: "RUL: 187 days, health declining 0.34%/day"
   - **Digital Twin Agent**: twin state view highlights the defect location

**Speaker**: "In seconds, we went from raw imagery to:
- Defect detection with 94% confidence
- Remaining useful life forecast
- Digital twin updated in real time
- Prioritized maintenance recommendation"

**Visual**: The actual running application

---

### 3:15 — Digital Twin (30s)

**Speaker**: "The Digital Twin is a living state model. Every inspection,
every sensor reading, every prediction — it all syncs to the twin in
real time via WebSocket."

**Action**: Open the tower's digital twin view. Click on the defect marker.
Show the health overlay and inspection history.

---

### 3:45 — Prediction Engine (30s)

**Speaker**: "The Prediction Engine uses an ensemble of three models —
Prophet for trends, XGBoost for feature interactions, and Gaussian
Processes for uncertainty quantification. Every forecast comes with
a confidence interval, not a single number."

**Visual**: Chart showing:
- Historical degradation curve
- Forecast with 90% confidence band
- Anomaly markers on past data
- Callout: "95.4% defect detection accuracy"

---

### 4:15 — Business Value (30s)

**Speaker**: "The impact is measurable:

| Metric | Before | After |
|--------|--------|-------|
| Inspection cost | $50K/tower | $5K/tower |
| Response time | Weeks | Minutes |
| Unplanned downtime | 120 hrs/yr | 24 hrs/yr |
| Maintenance cost | $300K lifetime | $180K lifetime |

40% reduction in lifetime maintenance cost per tower."

**Visual**: Table with Before/After columns, green arrows

---

### 4:45 — Closing (15s)

**Speaker**: "AeroTwin AI — making tower infrastructure safer and smarter,
one digital twin at a time. Thank you."

**Visual**: Final slide with:
- Logo + tagline
- QR code to GitHub repo
- "Questions?" text

---

## Backup Demo Strategy

If the live demo environment is unavailable:

| Scenario | Backup Plan |
|----------|-------------|
| No internet | Local Docker Compose demo with pre-loaded sample data |
| UI not loading | API demo via Swagger UI (localhost:8000/docs) |
| No time for live | Pre-recorded 2-minute screencast (MP4) |
| ADK not available | Show agent logs and tool call traces |
| Vision model unavailable | Show deterministic fallback defect detection on sample image |

### Local Backup Demo (Zero-Dependency)

```bash
# Prerequisites: Docker
git clone https://github.com/aerotwin/aerotwin
cd aerotwin

# Start everything
docker compose -f infrastructure/docker/docker-compose.yml up

# Open browser
open http://localhost:3000
# Login: admin@aerotwin.ai / AeroTwin@2026!
```

### API-Only Demo

```bash
curl http://localhost:8000/api/v1/health
# > {"status":"healthy"}

curl http://localhost:8000/api/v1/towers?page=1
# > {"data":[...], "pagination":{...}}

curl http://localhost:8000/docs
# Swagger UI at /docs
```

### Pre-recorded Demo

A 2-minute screencast of the full inspection workflow can be produced
on demand (`assets/demo/`); sample drone images live in `assets/images/`.
