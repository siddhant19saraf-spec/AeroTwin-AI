# AeroTwin AI — Kubernetes Architecture

## Overview

For customers requiring dedicated infrastructure, AeroTwin can be deployed
on **GKE** (Google Kubernetes Engine). The same container images are used
— only the orchestration layer changes.

## Cluster Topology

```
┌─────────────────────────────────────────────────┐
│              GKE Cluster (Autopilot)              │
│  ┌─────────────────────────────────────────────┐ │
│  │           aerotwin Namespace                 │ │
│  │                                              │ │
│  │  api:500m/512Mi × 3-20  ──── Service ─────┐ │ │
│  │  worker:1Gi/4Gi × 2-10  ──── Service ─────┤ │ │
│  │  frontend:256Mi/1Gi × 2-10 ── Service ────┤ │ │
│  │  cloud-sql-proxy × 2                       │ │ │
│  │                                             │ │ │
│  │  Ingress: aerotwin-ingress (GCE L7 LB) ────┘ │ │
│  └─────────────────────────────────────────────┘ │
│  ┌─────────────────────────────────────────────┐ │
│  │            monitoring Namespace               │ │
│  │  prometheus / grafana / otel-collector       │ │
│  └─────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────┘
```

## Key Manifests

| File | Purpose |
|------|---------|
| `k8s/namespace/aerotwin.yml` | Namespace, ResourceQuota, LimitRange |
| `k8s/api/deployment.yml` | API deployment, Service, HPA (3–20) |
| `k8s/worker/deployment.yml` | Worker deployment, HPA (2–10) |
| `k8s/frontend/deployment.yml` | Frontend deployment, Service, HPA |
| `k8s/ingress/ingress.yml` | GCE Ingress, ManagedCertificate, FrontendConfig |
| `k8s/database/cloud-sql-proxy.yml` | Cloud SQL Auth Proxy sidecar |
| `k8s/monitoring/` | Prometheus, Grafana, OTel Collector |

## HPA Configuration

- **API**: CPU > 70% or Memory > 80% → scale up 100%/60s, scale down 25%/5min
- **Worker**: CPU > 75% or Redis queue > 50 → scale up 100%/60s, scale down 25%/10min
- **Frontend**: CPU > 70% → scale up 100%/60s

## Rollout Strategy

- RollingUpdate: maxSurge=1, maxUnavailable=0 (zero-downtime)
- Readiness + Liveness + Startup probes on all pods
- preStop hook: 15s drain for graceful shutdown
- PodDisruptionBudget: minAvailable=1

## Secrets Management

- **External Secrets Operator** syncs from GCP Secret Manager
- `ExternalSecret` CRDs for each environment
- No secrets in Git — only references

## Cost Optimization on GKE

| Strategy | Savings |
|----------|---------|
| Autopilot cluster | ~40% vs standard |
| Preemptible nodepool for workers | ~60% on worker nodes |
| Cluster autoscaler (1–32 vCPU) | Pay only for used capacity |
| Committed-use discounts (1yr) | 20% off standard pricing |
