# API Reference

## Overview

Base URL: `https://api.aerotwin.ai/api/v1` (production)
Local: `http://localhost:8000/api/v1`

All API responses are JSON. All timestamps are ISO 8601 UTC.

## Authentication

### Headers

```
Authorization: Bearer <jwt_token>
X-API-Key: <api_key>  # Alternative for service accounts
X-CSRF-Token: <csrf_token>  # Required for mutating requests
```

### Endpoints

#### POST /auth/register
Create a new user account.

```json
// Request
{
  "email": "user@aerotwin.ai",
  "password": "SecureP@ss1",
  "name": "Jane Operator",
  "role": "inspector"
}

// Response 201
{
  "id": "usr_abc123",
  "email": "user@aerotwin.ai",
  "name": "Jane Operator",
  "role": "inspector",
  "created_at": "2026-07-25T10:30:00Z"
}
```

#### POST /auth/login
Authenticate and receive JWT tokens.

```json
// Request
{
  "email": "user@aerotwin.ai",
  "password": "SecureP@ss1"
}

// Response 200
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "expires_in": 3600,
  "user": {
    "id": "usr_abc123",
    "email": "user@aerotwin.ai",
    "name": "Jane Operator",
    "role": "inspector",
    "permissions": ["inspections:read", "inspections:write"]
  }
}
```

#### POST /auth/refresh
Refresh an expired access token.

```json
// Request
{
  "refresh_token": "eyJhbGciOiJIUzI1NiIs..."
}

// Response 200
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "expires_in": 3600
}
```

#### POST /auth/logout
Invalidate current session.

```
Headers: Authorization: Bearer <token>
Response: 204 No Content
```

---

## Endpoints

### Towers

#### GET /towers
List all telecom towers with pagination and filtering.

**Query Parameters**

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `page` | int | 1 | Page number |
| `page_size` | int | 20 | Items per page (max 100) |
| `status` | string | — | Filter: `active`, `maintenance`, `offline`, `decommissioned` |
| `search` | string | — | Search by name or location |
| `sort_by` | string | `name` | Sort field |
| `sort_order` | string | `asc` | `asc` or `desc` |
| `region` | string | — | Filter by region |

```json
// Response 200
{
  "data": [
    {
      "id": "twr_001",
      "name": "tower T-001",
      "status": "active",
      "region": "North Sea",
      "latitude": 56.23,
      "longitude": 2.45,
      "hub_height_m": 100,
      "rotor_diameter_m": 120,
      "capacity_mw": 3.6,
      "commissioned_at": "2020-03-15",
      "health_score": 0.87,
      "last_inspection": "2026-06-20T14:00:00Z",
      "defect_count": 3
    }
  ],
  "pagination": {
    "page": 1,
    "page_size": 20,
    "total_items": 150,
    "total_pages": 8
  }
}
```

#### GET /towers/{tower_id}
Get detailed tower information.

```json
// Response 200
{
  "id": "twr_001",
  "name": "tower T-001",
  "status": "active",
  "region": "North Sea",
  "latitude": 56.23,
  "longitude": 2.45,
  "hub_height_m": 100,
  "rotor_diameter_m": 120,
  "capacity_mw": 3.6,
  "commissioned_at": "2020-03-15",
  "manufacturer": "Vestas",
  "model": "V120-3.6",
  "serial_number": "V360-2020-1842",
  "health_score": 0.87,
  "metrics": {
    "total_operating_hours": 55440,
    "total_energy_mwh": 199584,
    "availability_pct": 97.3,
    "last_maintenance": "2026-05-10"
  },
  "digital_twin": {
    "status": "active",
    "last_sync": "2026-07-25T08:15:00Z",
    "version": 1042
  },
  "defects": [
    {
      "id": "def_001",
      "class": "crack",
      "severity": "high",
      "detected_at": "2026-06-20T14:30:00Z",
      "status": "open"
    }
  ]
}
```

#### POST /towers
Register a new tower.

```json
// Request
{
  "name": "tower T-051",
  "region": "Baltic Sea",
  "latitude": 55.12,
  "longitude": 14.78,
  "hub_height_m": 120,
  "rotor_diameter_m": 136,
  "capacity_mw": 4.2,
  "manufacturer": "Siemens Gamesa",
  "model": "SG 4.2-136",
  "commissioned_at": "2024-01-10"
}

// Response 201
{
  "id": "twr_051",
  "name": "tower T-051",
  "status": "active",
  "created_at": "2026-07-25T10:30:00Z"
}
```

---

### Inspections

#### GET /inspections
List inspection records.

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `tower_id` | UUID | — | Filter by tower |
| `status` | string | — | `scheduled`, `in_progress`, `completed`, `failed` |
| `from_date` | ISO date | — | Start date filter |
| `to_date` | ISO date | — | End date filter |

```json
// Response 200
{
  "data": [
    {
      "id": "ins_001",
      "tower_id": "twr_001",
      "type": "drone",
      "status": "completed",
      "scheduled_at": "2026-06-20T08:00:00Z",
      "completed_at": "2026-06-20T09:45:00Z",
      "defects_found": 3,
      "images_processed": 47
    }
  ],
  "pagination": { "page": 1, "page_size": 20, "total_items": 340 }
}
```

#### POST /inspections
Create and upload a new inspection.

```json
// Request (multipart/form-data)
{
  "tower_id": "twr_001",
  "type": "drone",
  "images": [<file1>, <file2>, ...],
  "notes": "Routine quarterly inspection"
}

// Response 201
{
  "id": "ins_052",
  "tower_id": "twr_001",
  "status": "in_progress",
  "images_uploaded": 47,
  "estimated_processing_time_s": 120,
  "created_at": "2026-07-25T10:30:00Z"
}
```

#### GET /inspections/{inspection_id}
Get inspection results including detected defects.

```json
// Response 200
{
  "id": "ins_001",
  "tower_id": "twr_001",
  "status": "completed",
  "type": "drone",
  "scheduled_at": "2026-06-20T08:00:00Z",
  "completed_at": "2026-06-20T09:45:00Z",
  "images_processed": 47,
  "defects": [
    {
      "id": "def_001",
      "class": "crack",
      "confidence": 0.94,
      "severity": "high",
      "image_index": 23,
      "bbox": [120, 340, 180, 420],
      "area_px": 4800
    }
  ],
  "summary": {
    "total_defects": 3,
    "by_severity": { "critical": 0, "high": 1, "medium": 1, "low": 1 },
    "by_class": { "crack": 1, "erosion": 1, "delamination": 1 },
    "recommendation": "Schedule repair for crack defect within 30 days"
  }
}
```

---

### Predictions

#### GET /predictions/remaining-life/{tower_id}
Get RUL forecast.

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `horizon_days` | int | 90 | Forecast horizon (30–365) |
| `confidence_level` | float | 0.9 | Confidence interval (0.5–0.99) |

```json
// Response 200
{
  "tower_id": "twr_003",
  "forecast_horizon_days": 90,
  "remaining_useful_life_days": 187,
  "confidence_interval": [134, 245],
  "health_score": 0.72,
  "degradation_rate": 0.0034,
  "anomaly_score": 0.12,
  "anomaly_threshold": 0.30,
  "is_anomaly": false,
  "recommended_maintenance": "Inspect in 60 days (routine)",
  "feature_importance": {
    "vibration_nacelle_x": 0.32,
    "windspeed_avg_24h": 0.21,
    "power_output_variance": 0.18
  }
}
```

#### GET /predictions/anomalies/{tower_id}
Get recent anomaly records.

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `lookback_hours` | int | 24 | How far back to check |
| `min_severity` | string | `low` | Minimum severity level |

```json
// Response 200
{
  "anomalies": [
    {
      "id": "anm_001",
      "timestamp": "2026-07-25T08:30:00Z",
      "metric": "vibration_nacelle_x",
      "value": 3.42,
      "expected_range": [0.5, 1.8],
      "deviation": 2.1,
      "severity": "high",
      "score": 0.87
    }
  ],
  "total_anomalies": 1
}
```

---

### Digital Twins

#### GET /digital-twins/{tower_id}
Get current digital twin state.

```json
// Response 200
{
  "twin_id": "twn_001",
  "tower_id": "twr_001",
  "status": "active",
  "version": 1042,
  "last_sync_at": "2026-07-25T08:15:00Z",
  "geometry": {
    "hub_height": 100,
    "rotor_diameter": 120,
    "member_count": 3,
    "mesh_url": "gs://aerotwin-models/twins/twr_001/current.obj"
  },
  "telemetry": {
    "timestamp": "2026-07-25T08:15:00Z",
    "wind_speed": 12.4,
    "wind_direction": 234,
    "power_output": 2.8,
    "rotor_speed": 13.2,
    "vibration": { "nacelle_x": 1.2, "nacelle_y": 0.8, "member_root": 2.1 }
  },
  "defects": [
    {
      "class": "crack",
      "confidence": 0.94,
      "position_3d": { "x": 12.5, "y": 34.2, "z": 48.0 },
      "severity": "high"
    }
  ],
  "predictions": {
    "rul_days": 187,
    "health_score": 0.72,
    "forecast_date": "2026-07-25"
  }
}
```

#### POST /digital-twins/{tower_id}/simulate
Run a what-if simulation on the digital twin.

```json
// Request
{
  "wind_speed": 25.0,
  "wind_direction": 180,
  "turbulence_intensity": 0.15,
  "ice_loading_kg": 500
}

// Response 200
{
  "simulation_id": "sim_001",
  "stress_profile": {
    "max_stress_mpa": 342,
    "yield_strength_mpa": 450,
    "safety_factor": 1.32,
    "hotspots": [
      { "member": 1, "position_m": 24.5, "stress_mpa": 342, "risk": "high" }
    ]
  },
  "predicted_defect_probability": 0.34,
  "recommendation": "Reduce power output to 60% during storm conditions"
}
```

---

### Reports

#### POST /reports
Generate an inspection or maintenance report.

```json
// Request
{
  "type": "inspection",
  "tower_id": "twr_001",
  "inspection_id": "ins_001",
  "format": "pdf",
  "include_sections": ["defects", "predictions", "recommendations"]
}

// Response 201
{
  "report_id": "rpt_001",
  "status": "generating",
  "estimated_completion_s": 30,
  "download_url": null
}
```

#### GET /reports/{report_id}/download
Download a generated report.

```
Response 302: Redirect to signed GCS URL
```

---

### Health

#### GET /health
Full system health check (cached 10s).

```json
// Response 200
{
  "status": "healthy",
  "version": "1.0.0",
  "uptime_seconds": 86400,
  "components": {
    "database": { "status": "healthy", "latency_ms": 3 },
    "redis": { "status": "healthy", "latency_ms": 1 },
    "agents": {
      "orchestrator": { "status": "healthy" },
      "vision": { "status": "degraded", "message": "Model warmup in progress" },
      "prediction": { "status": "healthy" },
      "digital_twin": { "status": "healthy" },
      "workflow": { "status": "healthy" }
    }
  },
  "timestamp": "2026-07-25T10:30:00Z"
}
```

#### GET /health/live
Simple liveness check.

```
Response 200: { "status": "alive" }
```

#### GET /health/ready
Readiness check (includes dependency verification).

```
Response 200: { "status": "ready", "database": "connected", "redis": "connected" }
Response 503: { "status": "not ready", "database": "disconnected" }
```

---

## Error Codes

| Code | HTTP Status | Description |
|------|-------------|-------------|
| `AUTH_INVALID_CREDENTIALS` | 401 | Email or password incorrect |
| `AUTH_TOKEN_EXPIRED` | 401 | JWT access token expired |
| `AUTH_TOKEN_INVALID` | 401 | JWT or API key malformed |
| `AUTH_INSUFFICIENT_PERMISSIONS` | 403 | User lacks required role/permission |
| `AUTH_CSRF_INVALID` | 403 | Missing or invalid CSRF token |
| `RATE_LIMIT_EXCEEDED` | 429 | Too many requests (see Retry-After header) |
| `VALIDATION_ERROR` | 422 | Request body validation failed |
| `NOT_FOUND` | 404 | Resource not found |
| `CONFLICT` | 409 | Resource already exists |
| `INSPECTION_IN_PROGRESS` | 409 | Inspection already being processed |
| `TOWER_OFFLINE` | 409 | Tower is in maintenance mode |
| `PREDICTION_INSUFFICIENT_DATA` | 422 | Not enough telemetry data for forecast |
| `INTERNAL_ERROR` | 500 | Unexpected server error (includes request_id) |

### Error Response Format

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Request validation failed",
    "request_id": "req_abc123",
    "details": [
      {
        "field": "email",
        "message": "value is not a valid email address",
        "type": "value_error"
      }
    ]
  }
}
```

---

## Pagination

All list endpoints return paginated responses:

```json
{
  "data": [...],
  "pagination": {
    "page": 1,
    "page_size": 20,
    "total_items": 150,
    "total_pages": 8
  }
}
```

`Link` header for cursor navigation:

```
Link: <https://api.aerotwin.ai/api/v1/towers?page=1>; rel="first",
      <https://api.aerotwin.ai/api/v1/towers?page=2>; rel="next",
      <https://api.aerotwin.ai/api/v1/towers?page=8>; rel="last"
```

---

## Rate Limits

| Tier | Limit | Window |
|------|-------|--------|
| Anonymous | 10 req/min | 1 minute |
| Authenticated | 100 req/min | 1 minute |
| API Key (service) | 1000 req/min | 1 minute |
| Admin | 5000 req/min | 1 minute |

Rate limit headers on every response:

```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 87
X-RateLimit-Reset: 1721884800
```
