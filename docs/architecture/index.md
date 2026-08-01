# AeroTwin AI — Architecture Documentation

## Overview
AeroTwin AI is an enterprise-grade digital twin platform for telecom tower
inspection, monitoring, and predictive maintenance.

## Contents

| Document | Description |
|----------|-------------|
| [Cloud Architecture](cloud-architecture.md) | GCP infrastructure, networking, services |
| [Kubernetes Architecture](kubernetes-architecture.md) | GKE deployment topology |
| [CI/CD Pipeline](cicd-pipeline.md) | Build, test, deploy workflows |
| [Security Architecture](../security/security-architecture.md) | Identity, authZ, API/WS protection, encryption |
| [Compliance Mapping](../security/compliance.md) | OWASP / ISO 27001 / SOC 2 / NIST CSF |
| [Deployment Guide](../deployment/deployment-guide.md) | Production deployment instructions |
| [Disaster Recovery](../deployment/disaster-recovery.md) | DR plan, RTO/RPO, runbooks |
| [Infrastructure Checklist](../deployment/infrastructure-checklist.md) | Pre-launch verification |
| [Production Readiness](../deployment/production-readiness.md) | Readiness assessment |
| [MLOps & Model Lifecycle](../mlops/architecture.md) | Registry, datasets, training, deployments, drift, explainability |
| [MLOps Deployment Guide](../mlops/deployment-guide.md) | Migrations, Vertex AI compatibility, operations |

## Technology Stack

| Layer | Technology |
|-------|------------|
| Runtime | Python 3.12, FastAPI, Uvicorn |
| Frontend | Next.js 14, React, TypeScript |
| Database | PostgreSQL 15 (Cloud SQL) |
| Cache | Redis 7 (Memorystore) |
| ML | PyTorch, ONNX, TensorRT |
| Infrastructure | Terraform, Cloud Run, GKE |
| CI/CD | GitHub Actions, Cloud Build |
| Monitoring | Prometheus, Grafana, OTel |
| Logging | Structured JSON, Cloud Logging |
| Security | Cloud Armor, IAM, Secret Manager |
