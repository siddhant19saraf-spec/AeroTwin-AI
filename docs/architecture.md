# AeroTwin AI — System Architecture

> Complete technical architecture documentation for the AeroTwin AI platform.

---

## Table of Contents

- [Overview](#overview)
- [High-Level Architecture](#high-level-architecture)
- [Architecture Diagram](#architecture-diagram)
- [Frontend Architecture](#frontend-architecture)
- [Backend Architecture](#backend-architecture)
- [AI Agent Architecture](#ai-agent-architecture)
- [Data Flow](#data-flow)
- [Component Diagram](#component-diagram)
- [Deployment Architecture](#deployment-architecture)

---

## Overview

AeroTwin AI is an **enterprise-grade, AI-powered digital twin platform** for telecom tower inspection and predictive maintenance. The system orchestrates autonomous drone missions, captures multi-modal sensor data, applies computer vision and machine learning, and generates actionable infrastructure intelligence.

### Key Design Principles

| Principle | Implementation |
|-----------|---------------|
| **Separation of Concerns** | Frontend, Backend, AI Agents, Infrastructure are isolated |
| **Production Reliability** | Circuit breaker, DLQ, bulkhead, graceful shutdown |
| **Security First** | RBAC, ABAC, rate limiting, MFA, AI prompt injection filtering |
| **Observability** | OpenTelemetry tracing, Prometheus metrics, structured logging |
| **Scalability** | Horizontal scaling via Kubernetes, async workers via Celery |

---

## Architecture Diagram

![Architecture Diagram](../assets/architecture/architecture-diagram.png)

```mermaid
graph TB
    subgraph "Data Sources"
        A[Drone Imagery]
        B[Tower Telemetry]
        C[Weather API]
        D[Fleet & Asset Records]
    end

    subgraph "Ingestion Layer"
        E[FastAPI<br/>REST + WebSocket]
        F[Celery Workers]
        G[Redis Queue]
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

    subgraph "Core Services"
        M[Digital Twin Engine]
        N[Prediction Engine]
        O[Vision Engine]
        P[Security Layer]
        Q[Reliability Layer]
        R[Observability]
    end

    subgraph "Storage"
        S[(PostgreSQL<br/>PostGIS)]
        T[(Redis)]
        U[(GCS<br/>Models/Media)]
    end

    subgraph "Frontend"
        V[Next.js 15<br/>Dashboard]
        W[Digital Twin Viewer]
        X[Mission Planner]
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
```

---

## Frontend Architecture

The frontend is a **Next.js 15** application using the **App Router** architecture.

### Stack

| Layer | Technology |
|-------|-----------|
| **Framework** | Next.js 15 (App Router) |
| **Language** | TypeScript 5 |
| **Styling** | Tailwind CSS + Material Design 3 |
| **Animation** | Framer Motion |
| **State** | Zustand |
| **Data** | React Query + SWR |
| **Testing** | Vitest + React Testing Library |

### Directory Structure

```
frontend/src/
├── app/            # Pages & routing (App Router)
├── components/     # Reusable UI components
├── hooks/          # Custom React hooks
├── lib/            # API client & utilities
└── stores/         # Zustand state stores
```

---

## Backend Architecture

The backend is a **FastAPI** application using the **AsyncIO** async runtime.

### Stack

| Layer | Technology |
|-------|-----------|
| **Framework** | FastAPI + Uvicorn |
| **Language** | Python 3.12 |
| **Database** | PostgreSQL 16 + PostGIS |
| **Cache/Queue** | Redis 7 |
| **Async Workers** | Celery + Celery Beat |
| **Testing** | pytest + pytest-asyncio |

### Key Patterns

- **Factory pattern** for FastAPI app creation
- **AsyncIO** throughout (async_session, async endpoints)
- **Dependency injection** via FastAPI's `Depends()`
- **Circuit breaker** for resilience (3-state: closed → open → half-open)
- **Structured logging** with JSON
- **Observability** via OpenTelemetry middleware

---

## AI Agent Architecture

The AI agent pipeline is built with **Google ADK** (Agent Development Kit) and **Gemini 2.5**.

### Pipeline Stages

| Stage | Agent | Responsibility |
|-------|-------|----------------|
| ① | Weather Intelligence Agent | Weather conditions & flight feasibility |
| ② | Mission Agent | Flight path & waypoint planning |
| ③ | Drone Operations Agent | Fleet management & telemetry |
| ④ | Vision Inspector Agent | Defect detection & classification |
| ⑤ | Digital Twin Agent | Sync inspection data to tower twin |
| ⑥ | Prediction Agent | RUL forecast & failure probability |
| ⑦ | Safety Compliance Agent | Regulatory compliance & audit |
| ⑧ | Executive Reporting Agent | Report generation & insights |
| ⑨ | Notification Agent | Alerts & team notifications |

### Tech Stack

| Component | Technology |
|-----------|-----------|
| **Agent Framework** | Google ADK |
| **LLM** | Gemini 2.5 Multimodal |
| **Computer Vision** | PyTorch + YOLOv8 + ONNX Runtime |
| **ML Platform** | Vertex AI |
| **Prediction** | Time-series ensemble models |

---

## Deployment Architecture

The platform is designed to deploy on **Google Cloud Platform** using a hybrid of serverless (Cloud Run) and container orchestration (Kubernetes).

### Environments

| Environment | Infrastructure |
|-------------|---------------|
| **Development** | Docker Compose |
| **Staging** | Cloud Run + Cloud SQL |
| **Production** | GKE / Cloud Run + Cloud SQL |

### Terraform Modules

| Module | Purpose |
|--------|---------|
| `cloud_run` | Serverless deployment |
| `cloud_sql` | Managed PostgreSQL |
| `database` | Database schema & IAM |
| `iam` | Identity & Access Management |
| `monitoring` | Prometheus, Grafana, OTel |
| `networking` | VPC, Subnet, Firewall |
| `registry` | Artifact Registry |
| `secrets` | Secret Manager |
| `storage` | GCS buckets |

See the individual docs in [Infrastructure Documentation](https://github.com/siddhant19saraf-spec/AeroTwin-AI/tree/master/infrastructure/terraform) for details.
