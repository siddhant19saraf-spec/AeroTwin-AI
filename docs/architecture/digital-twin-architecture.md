# Digital Twin Architecture

## Overview

The Digital Twin Engine creates and maintains a **real-time synchronized virtual representation** of every telecom tower. It combines static CAD geometry with live operational data, defect overlays, and predictive state simulations.

## Core Concepts

### Twin State Machine

```
┌─────────┐     ┌──────────┐     ┌──────────┐
│ CREATED │────▶│ SYNCHING │────▶│  ACTIVE  │
└─────────┘     └──────────┘     └────┬─────┘
                                      │
                         ┌────────────┼────────────┐
                         ▼            ▼            ▼
                   ┌──────────┐ ┌──────────┐ ┌──────────┐
                   │ SIMULATING│ │ DEGRADED │ │ STALE   │
                   └──────────┘ └──────────┘ └──────────┘
                         │            │            │
                         └────────────┼────────────┘
                                      ▼
                               ┌──────────┐
                               │ ARCHIVED │
                               └──────────┘
```

### Data Model

```python
class DigitalTwinState(BaseModel):
    twin_id: UUID
    tower_id: UUID
    status: TwinStatus  # CREATED | SYNCHING | ACTIVE | SIMULATING | DEGRADED | STALE | ARCHIVED
    version: int
    geometry: towerGeometry  # 3D mesh references
    telemetry: TelemetrySnapshot  # Latest sensor readings
    defects: list[DefectAnnotation]  # Active defects on twin
    predictions: PredictionSnapshot  # Latest RUL + anomaly scores
    last_sync_at: datetime
    last_updated_at: datetime
    simulated_at: datetime | None
```

## Sync Pipeline

```mermaid
sequenceDiagram
    participant S as Sensor/SCADA
    participant I as Ingestion API
    participant Q as Redis Queue
    participant E as Twin Engine
    participant DB as PostgreSQL
    participant WS as WebSocket
    participant UI as Frontend Viewer

    S->>I: Telemetry data point
    I->>Q: Enqueue state update
    Q->>E: Dequeue & process
    E->>E: Compute delta from current state
    E->>DB: Persist new state version
    E->>WS: Broadcast state delta
    WS->>UI: Apply delta to twin view
    UI->>UI: Update visual representations
```

## Twin Visualization

The digital twin viewer renders real-time tower state:

- **TwinStateView**: Health score, state machine status, and live sensor values
- **DefectOverlay**: Color-coded defect markers at exact GPS-relative positions
- **HistoryTimeline**: Scrub through historical states to visualize degradation progression
- **WebSocket sync**: state deltas applied to the view in real time

## Simulation Engine

```python
# Simulate member stress under given wind conditions
async def simulate_stress_profile(
    twin: DigitalTwin,
    wind_speed: float,
    wind_direction: float,
    turbulence_intensity: float,
) -> StressProfile:
    # 1. Load member FEM coefficients from twin metadata
    # 2. Compute aerodynamic loads (BEM theory)
    # 3. Apply material fatigue model
    # 4. Return stress hotspots colored by severity
```

## State Reconciliation

When conflicts arise between sensor data and predicted state:

1. **Trust sensor data** over predictions for current state
2. **Flag discrepancy** for human review if delta > threshold
3. **Update prediction model** with corrected ground truth
4. **Re-simulate** forward predictions from corrected state

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/digital-twins/{tower_id}` | GET | Get current twin state |
| `/api/v1/digital-twins/{tower_id}/sync` | POST | Trigger manual sync |
| `/api/v1/digital-twins/{tower_id}/simulate` | POST | Run what-if simulation |
| `/api/v1/digital-twins/{tower_id}/history` | GET | State version history |
| `/api/v1/digital-twins/{tower_id}/ws` | WS | Real-time state stream |
