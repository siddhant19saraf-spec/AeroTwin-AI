# System Architecture

## Overview

AeroTwin AI is a **multi-agent AI platform** built on a **modular, event-driven microservices** architecture. The system is designed for horizontal scalability, enterprise security, and real-time digital twin synchronization.

## Architecture Principles

1. **Separation of Concerns** — Each engine (Vision, Prediction, Digital Twin) is independently deployable
2. **Agent-Based AI** — Google ADK orchestrates specialized agents that collaborate on complex workflows
3. **Eventual Consistency** — Digital twin state converges via asynchronous event propagation
4. **Defense in Depth** — Security at every layer (network, application, data, AI)
5. **Observability by Design** — Every component emits structured logs, metrics, and traces

## System Layers

### 1. Data Ingestion Layer

```mermaid
graph LR
    A[Drone Imagery] --> B[Upload API]
    B --> C[Worker Queue]
    C --> D[Vision Processor]
    C --> E[Metadata Indexer]
    D --> F[(Model Artifacts<br/>GCS)]
    E --> G[(PostgreSQL)]
```

Handles multi-modal data ingestion:
- **Drone imagery**: High-res RGB + thermal, uploaded via multipart API
- **SCADA telemetry**: Time-series from tower controllers (10Hz)
- **Weather data**: External API polling (Windy, OpenWeather)
- **Vibration data**: Accelerometer spectra from condition monitoring systems

### 2. AI Agent Layer (Google ADK)

```mermaid
graph TB
    subgraph "Google ADK Orchestrator"
        O[Orchestrator Agent]
        O -- Tool dispatch --> V[Vision Agent]
        O -- Tool dispatch --> P[Prediction Agent]
        O -- Tool dispatch --> D[Digital Twin Agent]
        O -- Tool dispatch --> W[Workflow Agent]
    end

    subgraph "Agent Tools"
        V --> V1[analyze_inspection_image]
        V --> V2[detect_surface_defects]
        P --> P1[forecast_remaining_useful_life]
        P --> P2[detect_anomalies]
        D --> D1[sync_tower_state]
        D --> D2[simulate_stress_profile]
        W --> W1[generate_maintenance_plan]
        W --> W2[create_inspection_report]
    end

    subgraph "Agent Memory"
        O --> M1[Shared Context<br/>PostgreSQL]
        O --> M2[Conversation History<br/>Redis]
    end
```

Each agent has:
- **Dedicated tools** with typed schemas (enforced by ADK)
- **Shared context** via PostgreSQL state store
- **Conversation memory** via Redis for multi-turn reasoning
- **Error handling** via the reliability layer (circuit breaker, DLQ)

### 3. Core Platform Layer

```mermaid
graph TB
    subgraph "API Gateway"
        R[FastAPI Router]
        S[Security Middleware]
        T[Rate Limiter]
        U[CSRF Protection]
    end

    subgraph "Reliability"
        CB[Circuit Breaker]
        DLQ[Dead Letter Queue]
        BH[Bulkhead]
        GS[Graceful Shutdown]
    end

    subgraph "Observability"
        TR[Trace Middleware]
        ME[Metrics Middleware]
        HL[Health Registry]
        LG[Structured Logging]
    end

    subgraph "Business Logic"
        TW[Tower Service]
        IN[Inspection Service]
        MS[Mission Service]
        DF[Defect Service]
        RP[Report Service]
        NT[Notification Service]
    end

    R --> S --> T --> U
    U --> TW
    U --> IN
    U --> MS
    U --> DF
    U --> RP
    U --> NT

    TW --> CB
    IN --> CB
    MS --> CB
    DF --> DLQ
    RP --> DLQ

    R --> TR
    R --> ME
    R --> HL
    R --> LG
```

### 4. Storage Layer

| Store | Technology | Data |
|-------|-----------|------|
| Primary DB | PostgreSQL 15 | Users, towers, inspections, missions, defects, reports |
| Cache | Redis 7 | Session state, task queue, real-time digital twin state |
| Object Storage | GCS | Drone images, model weights, inspection reports (PDF) |
| ML Models | ONNX + GCS | YOLOv8 weights, Prophet/XGBoost serialized models |

## Data Flow: End-to-End Inspection

```mermaid
sequenceDiagram
    participant U as User (Dashboard)
    participant API as API Gateway
    participant ADK as ADK Orchestrator
    participant V as Vision Agent
    participant P as Prediction Agent
    participant DT as Digital Twin Agent
    participant DB as PostgreSQL
    participant GCS as GCS Storage

    U->>API: Upload inspection images
    API->>DB: Create inspection record
    API->>ADK: Dispatch inspection workflow

    ADK->>V: Analyze images (tool call)
    V->>GCS: Load image
    V->>V: Run YOLOv8 inference
    V-->>ADK: Defect results with confidence

    ADK->>P: Predict degradation (tool call)
    P->>DB: Load historical data
    P->>P: Run ensemble model
    P-->>ADK: RUL forecast with uncertainty

    ADK->>DT: Update digital twin (tool call)
    DT->>DT: Simulate stress profile
    DT->>DB: Persist twin state
    DT-->>ADK: Updated twin state

    ADK-->>API: Workflow complete
    API-->>U: Inspection results + twin update
```

## Deployment Architecture

```mermaid
graph TB
    subgraph "GCP Cloud Run"
        API[API Service<br/>3-20 instances]
        WK[Worker Service<br/>2-10 instances]
        FE[Frontend Service<br/>2-10 instances]
    end

    subgraph "GCP Cloud SQL"
        PG[(PostgreSQL<br/>HA with replica<br/>us-central1)]
    end

    subgraph "GCP Memorystore"
        RD[(Redis<br/>Standard HA<br/>5GB)]
    end

    subgraph "GCP Storage"
        GCS1[(Models<br/>Bucket)]
        GCS2[(Media<br/>Bucket)]
        GCS3[(Reports<br/>Bucket)]
    end

    subgraph "GCP Networking"
        LB[Cloud Load Balancer]
        CDN[Cloud CDN]
        WAF[Cloud Armor]
        VPN[Serverless VPC Connector]
    end

    Internet --> LB
    LB --> WAF
    WAF --> CDN
    CDN --> FE
    LB --> API
    API --> VPN --> PG
    API --> VPN --> RD
    WK --> VPN --> PG
    WK --> VPN --> RD
    API --> GCS1
    API --> GCS2
    WK --> GCS2
    WK --> GCS3

    subgraph "Observability"
        OT[OpenTelemetry]
        PM[Prometheus]
        GF[Grafana]
        LOG[Cloud Logging]
    end

    API --> OT
    WK --> OT
    FE --> OT
    OT --> PM
    OT --> LOG
    PM --> GF
```

## Security Architecture

```mermaid
graph TB
    subgraph "Network Security"
        WAF[Cloud Armor WAF]
        DDoS[DDoS Protection]
        TLS[TLS 1.3 Termination]
    end

    subgraph "Application Security"
        JWT[JWT Authentication]
        RBAC[Role-Based Access<br/>7 Roles, 67 Permissions]
        ABAC[Attribute-Based<br/>Access Control]
        RL[Rate Limiter<br/>Per-User/IP/Route]
        CSRF[CSRF Protection]
    end

    subgraph "AI Security"
        PF[Prompt Filter]
        IV[Input Validation]
        OD[Output Sanitization]
        TV[Tool Validation]
    end

    subgraph "Infrastructure Security"
        IAM[IAM Least-Privilege]
        SM[Secret Manager]
        WIF[Workload Identity]
        AL[Audit Logging]
    end

    Internet --> TLS --> WAF --> DDoS
    DDoS --> JWT --> RBAC --> ABAC
    ABAC --> RL --> CSRF
    CSRF --> PF --> IV --> OD --> TV
```

## Scalability

| Component | Strategy | Scaling Trigger |
|-----------|----------|----------------|
| API | Horizontal (Cloud Run HPA) | CPU > 70%, Memory > 80% |
| Worker | Horizontal (Cloud Run HPA) | CPU > 75%, Queue depth > 50 |
| Frontend | Horizontal (Cloud Run HPA) | CPU > 70% |
| Database | Vertical + Read Replicas | CPU > 80%, connections > 150 |
| Redis | Vertical + Cluster Mode | Memory > 70% |
| Storage | Automatic (GCS) | — |

## Reliability Patterns

- **Circuit Breaker**: 3-state (Closed → Open → Half-Open), per-service isolation
- **Bulkhead**: Semaphore isolation for critical vs non-critical paths
- **Dead Letter Queue**: Ring buffer with per-queue handlers, replay, and stats
- **Graceful Shutdown**: 5-phase (health → drain → flush → close → exit), 30s timeout
- **Retry with Backoff**: Exponential backoff with jitter for transient failures

## Monitoring & Observability

Every component emits:
- **Structured JSON logs** via structlog (request ID, trace ID, duration, status)
- **Prometheus metrics** (request count, latency histograms, error rate, queue depth)
- **Distributed traces** via OpenTelemetry (end-to-end request tracing)
- **Health checks** (liveness + readiness + startup probes)

**Dashboards** (Grafana):
- Request rate / latency / error rate
- Database query performance
- Queue depth and worker utilization
- Digital twin sync status
- Agent call frequency and success rate
