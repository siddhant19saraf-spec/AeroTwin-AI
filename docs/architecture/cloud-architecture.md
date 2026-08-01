# AeroTwin AI — Cloud Architecture

## Overview

AeroTwin runs on **Google Cloud Platform** with a multi-region, multi-service
architecture. The application is containerized and deployed via Cloud Run (primary)
with GKE as an advanced option for prod. Infrastructure is managed entirely via
Terraform IaC.

## High-Level Diagram

```
                         Cloud DNS (aerotwin.ai)
                               │
                     Cloud Load Balancer (SSL)
                      /                  \
              api.aerotwin.ai        app.aerotwin.ai
                     │                     │
              Cloud Run (API)       Cloud Run (Frontend)
                     │                     │
          ┌──────────┼──────────┐          │
          │          │          │          │
     Cloud SQL  Memorystore   GCS       Cloud CDN
    (Postgres)   (Redis)   (Models,     (Static
                           Media,      Assets)
                           Reports)
          │          │
     Serverless VPC Connector
          │
     Private VPC Network (10.0.0.0/20)
```

## Components

| Component | Service | Runtime | Scaling |
|-----------|---------|---------|---------|
| API | Cloud Run | Python 3.12 Uvicorn | HPA 3–20 instances |
| Worker | Cloud Run | Python 3.12 Celery | HPA 2–10 instances |
| Frontend | Cloud Run | Next.js 14 | HPA 2–10 instances |
| Database | Cloud SQL | PostgreSQL 15 | db-custom-4-15360 |
| Cache | Memorystore | Redis 7 | Standard 5GB HA |
| Storage | GCS | Object storage | Regional |
| Monitoring | Cloud Monitoring + Grafana | SaaS | — |
| Logging | Cloud Logging + Fluent Bit | Structured | — |
| Tracing | Cloud Trace / OpenTelemetry | OTel Collector | — |

## Networking

- **VPC**: Custom mode, regional, with private Google access
- **Subnet**: 10.0.0.0/20 (us-central1)
- **Cloud NAT**: Outbound access for private instances
- **Serverless VPC Connector**: Cloud Run → VPC (10.8.0.0/28)
- **Private Service Access**: Cloud SQL, Memorystore via VPC peering
- **Firewall**: Ingress restricted to health check ranges + VPC CIDR

## Security

- All traffic encrypted in transit (TLS 1.3)
- Workload Identity: Cloud Run SA → GCP resources
- Secrets Manager: DB creds, API keys, JWT secret
- Cloud Armor: WAF, DDoS protection, rate limiting
- IAM least-privilege: separate SAs per service

## Disaster Recovery

| Scenario | RTO | RPO | Strategy |
|----------|-----|-----|----------|
| Region outage | 1 hour | 5 min | Cross-region replica promotion |
| DB corruption | 2 hours | 1 day (PITR: 7 days) | Point-in-time recovery |
| Accidental delete | 1 hour | 15 min | Cloud SQL autorotation |
| Full disaster | 4 hours | 1 day | GCS backups + DR region deploy |

## Cost Optimization

- **Cloud Run**: pay-per-request, scale to zero (dev/staging)
- **Cloud SQL**: committed-use discounts, autoregrade for dev
- **GCS**: lifecycle transitions to Nearline → Archive
- **Preemptible VMs**: for batch ML inference
