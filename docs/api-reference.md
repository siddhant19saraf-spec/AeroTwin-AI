# API Reference

Complete API reference for the AeroTwin AI platform.

> **Interactive API docs**: Start the backend and visit `http://localhost:8000/docs` (Swagger UI) or `http://localhost:8000/redoc` (ReDoc).

---

## Table of Contents

- [Authentication](#authentication)
- [Health](#health)
- [Towers](#towers)
- [Drones](#drones)
- [Missions](#missions)
- [Inspections](#inspections)
- [Vision](#vision)
- [Digital Twins](#digital-twins)
- [Predictions](#predictions)
- [Reports](#reports)
- [Notifications](#notifications)
- [Maintenance](#maintenance)
- [Users](#users)
- [Admin](#admin)
- [Agents](#agents)
    - [Endpoint Reference](#endpoint-reference)

---

## Authentication

All API requests require a valid JWT token.

### Login

Exchange credentials for access and refresh tokens.

```http
POST /api/v1/auth/login
Content-Type: application/json
```

**Request Body**

```json
{
  "email": "admin@aerotwin.ai",
  "password": "AeroTwin@2026!"
}
```

**Response**

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "refresh_token": "dGhpcyBpcyBhIHJlZnJlc2g...",
  "token_type": "bearer",
  "expires_in": 3600,
  "user": {
    "id": "uuid-here",
    "email": "admin@aerotwin.ai",
    "name": "Admin User",
    "role": "admin"
  }
}
```

### Register

Register a new user account.

```http
POST /api/v1/auth/register
Content-Type: application/json
```

**Request Body**

```json
{
  "email": "user@example.com",
  "password": "secure-password",
  "name": "Jane Doe",
  "organization_id": "org-uuid"
}
```

### Refresh Token

```http
POST /api/v1/auth/refresh
Content-Type: application/json
Authorization: Bearer <refresh_token>
```

---

## Towers

### List All Towers

```http
GET /api/v1/towers
Authorization: Bearer <access_token>
```

**Query Parameters**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `skip` | integer | 0 | Number of records to skip |
| `limit` | integer | 100 | Maximum records to return |
| `status` | string | — | Filter by status (`active`, `inactive`, `decommissioned`) |
| `organization_id` | string (UUID) | — | Filter by organization |

### Get Tower

```http
GET /api/v1/towers/{tower_id}
Authorization: Bearer <access_token>
```

### Create Tower

```http
POST /api/v1/towers
Authorization: Bearer <access_token>
Content-Type: application/json
```

**Request Body**

```json
{
  "name": "Tower A-127",
  "location": {
    "latitude": 28.6139,
    "longitude": 77.2090,
    "altitude": 45.0
  },
  "height": 60.0,
  "type": "macro",
  "organization_id": "org-uuid"
}
```

### Update Tower

```http
PUT /api/v1/towers/{tower_id}
Authorization: Bearer <access_token>
Content-Type: application/json
```

### Delete Tower

```http
DELETE /api/v1/towers/{tower_id}
Authorization: Bearer <access_token>
```

---

## Drones

### List Drones

```http
GET /api/v1/drones
Authorization: Bearer <access_token>
```

### Connect Drone

```http
POST /api/v1/drones/connect
Authorization: Bearer <access_token>
Content-Type: application/json
```

**Request Body**

```json
{
  "drone_id": "D-07",
  "connection_string": "udp://:14540",
  "system_id": 1
}
```

### Get Telemetry Stream

```http
GET /ws/telemetry/{drone_id}
```

WebSocket endpoint for real-time telemetry.

---

## Missions

### Create Mission

```http
POST /api/v1/missions
Authorization: Bearer <access_token>
Content-Type: application/json
```

**Request Body**

```json
{
  "name": "Tower A-127 Inspection",
  "tower_id": "tower-uuid",
  "waypoints": [
    {
      "latitude": 28.6139,
      "longitude": 77.2090,
      "altitude": 85.0,
      "heading": 270
    }
  ],
  "planned_duration": 1800
}
```

### Execute Mission

```http
POST /api/v1/missions/{mission_id}/execute
Authorization: Bearer <access_token>
```

---

## Vision

### Upload Image

```http
POST /api/v1/vision/inspect
Authorization: Bearer <access_token>
Content-Type: multipart/form-data
```

### Query Defects

```http
GET /api/v1/vision/defects
Authorization: Bearer <access_token>
```

---

## Digital Twins

### Get Twin State

```http
GET /api/v1/twins/{tower_id}
Authorization: Bearer <access_token>
```

### Sync Twin

```http
POST /api/v1/twins/{tower_id}/sync
Authorization: Bearer <access_token>
```

---

## Predictions

### Get Health Prediction

```http
GET /api/v1/predict/{tower_id}
Authorization: Bearer <access_token>
```

### List Predictions

```http
GET /api/v1/predict
Authorization: Bearer <access_token>
```

---

## Reports

### Generate Report

```http
POST /api/v1/reports/generate
Authorization: Bearer <access_token>
Content-Type: application/json
```

### Download Report

```http
GET /api/v1/reports/{report_id}/download
Authorization: Bearer <access_token>
```

---

## Notifications

### List Notifications

```http
GET /api/v1/notifications
Authorization: Bearer <access_token>
```

### WebSocket Real-Time

```http
GET /ws/notifications
```

---

## Maintenance

### List Work Orders

```http
GET /api/v1/maintenance/work-orders
Authorization: Bearer <access_token>
```

### Create Work Order

```http
POST /api/v1/maintenance/work-orders
Authorization: Bearer <access_token>
Content-Type: application/json
```

---

## Users

### List Users

```http
GET /api/v1/users
Authorization: Bearer <access_token>
```

### Get Current User

```http
GET /api/v1/users/me
Authorization: Bearer <access_token>
```

---

## Admin

### List Organizations

```http
GET /api/v1/admin/organizations
Authorization: Bearer <access_token>
```

---

## Agents

The AI agent endpoints allow interaction with the Google ADK agent pipeline.

### Execute Agent Workflow

```http
POST /api/v1/agent/workflow
Authorization: Bearer <access_token>
Content-Type: application/json
```

**Request Body**

```json
{
  "workflow": "inspection",
  "input_data": {
    "tower_id": "tower-uuid",
    "inspection_id": "inspection-uuid"
  },
  "agent_sequence": ["weather", "mission", "vision", "twin", "predict"]
}
```

---

## Endpoint Reference

| Method | Path | Tags |
|--------|------|------|
| POST | /api/v1/auth/login | Authentication |
| POST | /api/v1/auth/register | Authentication |
| POST | /api/v1/auth/refresh | Authentication |
| GET | /api/v1/health | Health |
| GET | /api/v1/towers | Towers |
| POST | /api/v1/towers | Towers |
| GET | /api/v1/towers/{id} | Towers |
| PUT | /api/v1/towers/{id} | Towers |
| DELETE | /api/v1/towers/{id} | Towers |
| GET | /api/v1/drones | Drones |
| POST | /api/v1/drones/connect | Drones |
| GET | /ws/telemetry/{id} | Telemetry |
| POST | /api/v1/missions | Missions |
| POST | /api/v1/missions/{id}/execute | Missions |
| POST | /api/v1/vision/inspect | Vision |
| GET | /api/v1/vision/defects | Vision |
| GET | /api/v1/twins/{id} | Digital Twins |
| POST | /api/v1/twins/{id}/sync | Digital Twins |
| GET | /api/v1/predict/{id} | Predictions |
| GET | /api/v1/predict | Predictions |
| POST | /api/v1/reports/generate | Reports |
| GET | /api/v1/reports/{id}/download | Reports |
| GET | /api/v1/notifications | Notifications |
| GET | /ws/notifications | Notifications |
| GET | /api/v1/maintenance/work-orders | Maintenance |
| POST | /api/v1/maintenance/work-orders | Maintenance |
| GET | /api/v1/users | Users |
| GET | /api/v1/users/me | Users |
| GET | /api/v1/admin/organizations | Admin |
| POST | /api/v1/agent/workflow | AI Agents |

> **Total: 31 endpoints** across 11 resource groups
