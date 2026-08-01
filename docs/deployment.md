# Deployment Guide

Complete deployment guide for the AeroTwin AI platform.

> **Prerequisites**: Docker 24+, Node.js 20+, Python 3.12+, PostgreSQL 16+, Redis 7+

---

## Table of Contents

- [Quick Deploy](#quick-deploy)
- [Docker Compose](#docker-compose)
- [Kubernetes](#kubernetes)
- [Google Cloud Platform (Recommended)](#google-cloud-platform-recommended)
- [Environment Variables](#environment-variables)
- [Post-Deployment](#post-deployment)
- [Troubleshooting](#troubleshooting)

---

## Quick Deploy

### One-Command Deploy (Docker Compose)

```bash
# Clone the repository
git clone https://github.com/siddhant19saraf-spec/AeroTwin-AI.git
cd AeroTwin-AI

# Deploy all services
docker compose -f infrastructure/docker/docker-compose.yml up -d --build

# Add monitoring (optional)
docker compose -f infrastructure/docker/docker-compose.yml \
  -f infrastructure/docker/docker-compose.monitoring.yml up -d

# Verify
curl http://localhost:8000/health
curl http://localhost:3000
```

| Service | URL | Credentials |
|---------|-----|-------------|
| Frontend | http://localhost:3000 | — |
| API | http://localhost:8000 | — |
| API Docs | http://localhost:8000/docs | — |
| Grafana | http://localhost:3001 | admin / aerotwin |
| Prometheus | http://localhost:9090 | — |
| PostgreSQL | localhost:5432 | postgres / aerotwin |
| Redis | localhost:6379 | — |

---

## Docker Compose

### Production Composition

The `docker-compose.yml` includes all services:

```
- postgres      # PostgreSQL 16 with PostGIS
- redis         # Redis 7
- api           # FastAPI backend
- worker        # Celery worker
- beat          # Celery beat scheduler
- frontend      # Next.js 15 dashboard
- otel-collector # OpenTelemetry collector
- prometheus    # Prometheus
- grafana       # Grafana
```

### Commands

```bash
# Start all services
docker compose -f infrastructure/docker/docker-compose.yml up -d

# View logs
docker compose logs -f

# Restart a specific service
docker compose restart api

# Scale workers
docker compose up --scale worker=4 -d

# Stop all services
docker compose down

# Clean all data
docker compose down -v
```

### Docker Compose Files

| File | Purpose |
|------|---------|
| `infrastructure/docker/docker-compose.yml` | Main services |
| `infrastructure/docker/docker-compose.prod.yml` | Production overrides |
| `infrastructure/docker/docker-compose.monitoring.yml` | Monitoring stack |

---

## Kubernetes

### Prerequisites

- Kubernetes 1.27+
- Helm 3.12+
- Google Cloud SDK (for GCP)

### Helm Deployment

```bash
# 1. Create namespace
kubectl create namespace aerotwin

# 2. Configure values
cp infrastructure/helm/aerotwin/values.yaml my-values.yaml
# Edit my-values.yaml with your settings

# 3. Deploy
helm install aerotwin ./infrastructure/helm/aerotwin \
  -f my-values.yaml \
  --namespace aerotwin

# 4. Verify
kubectl -n aerotwin get pods
kubectl -n aerotwin get svc
```

### Helm Values

Key values to configure in `values.yaml`:

```yaml
# API image
api:
  image:
    repository: us-central1-docker.pkg.dev/my-project/aerotwin/aerotwin-api
    tag: v1.0.0
  env:
    DATABASE_URL: postgresql+asyncpg://user:pass@postgres:5432/aerotwin
    REDIS_URL: redis://redis:6379/0
    GOOGLE_API_KEY: your-gemini-key

# Frontend image
frontend:
  image:
    repository: us-central1-docker.pkg.dev/my-project/aerotwin/aerotwin-frontend
    tag: v1.0.0
  env:
    NEXT_PUBLIC_API_URL: https://api.aerotwin.ai

# Database
postgres:
  auth:
    password: your-password
  image:
    repository: postgis/postgis
    tag: 16-master

# Monitoring
monitoring:
  enabled: true
  prometheus:
    enabled: true
  grafana:
    enabled: true
```

### Kubernetes Manifests

Raw Kubernetes manifests are available in `infrastructure/k8s/`:

```
infrastructure/k8s/
├── api/           # API deployment & service
├── frontend/      # Frontend deployment & service
├── database/      # Cloud SQL proxy
├── worker/        # Celery worker deployment
├── namespace/     # Namespace definition
├── ingress/       # Ingress configuration
├── monitoring/    # Prometheus, Grafana, OTel
├── security/      # Network policies
└── monitoring/    # Observability
```

---

## Google Cloud Platform (Recommended)

### Prerequisites

```bash
# Install Google Cloud SDK
curl https://sdk.cloud.google.com | bash
exec -l $SHELL
gcloud auth login

# Enable required APIs
gcloud services enable run.googleapis.com artifactregistry.googleapis.com \
  sqladmin.googleapis.com secretmanager.googleapis.com \
  monitoring.googleapis.com logging.googleapis.com
```

### Terraform Deployment

```bash
# 1. Navigate to Terraform
cd infrastructure/terraform

# 2. Initialize
terraform init

# 3. Plan
terraform plan \
  -var="project_id=your-project-id" \
  -var="region=us-central1" \
  -var="domain=aerotwin.io"

# 4. Apply
terraform apply \
  -var="project_id=your-project-id" \
  -var="region=us-central1" \
  -var="domain=aerotwin.io" \
  -auto-approve
```

### Terraform Modules

| Module | Purpose |
|--------|---------|
| `cloud_run` | Deploy API and frontend as serverless containers |
| `cloud_sql` | Managed PostgreSQL with Cloud SQL |
| `memorystore` | Managed Redis |
| `gcs_buckets` | Model storage and media |
| `iam` | IAM roles and permissions |
| `secrets` | Secret Manager integration |
| `monitoring` | Cloud Monitoring (Prometheus, Grafana) |
| `networking` | VPC, subnet, firewall rules |
| `registry` | Artifact Registry for container images |

---

## Environment Variables

### Backend (`.env`)

```bash
# Database
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/aerotwin

# Redis
REDIS_URL=redis://localhost:6379/0

# Security
SECRET_KEY=your-secret-key-here  # openssl rand -hex 32
GOOGLE_API_KEY=your-gemini-api-key

# Storage
GCS_BUCKET=aerotwin-media
GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account.json

# Authentication
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=60
REFRESH_TOKEN_EXPIRE_DAYS=7

# Email
SMTP_HOST=smtp.sendgrid.net
SMTP_PORT=587
SMTP_USER=apikey
SMTP_PASSWORD=your-sendgrid-api-key

# External APIs
WEATHER_API_KEY=your-weather-api-key
MAVSDK_CONNECTION_STRING=udp://:14540

# Environment
ENVIRONMENT=production
DEBUG=False
LOG_LEVEL=INFO
```

### Frontend (`.env.local`)

```bash
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_DEMO_MODE=true
NEXT_PUBLIC_GOOGLE_MAPS_API_KEY=your-maps-api-key
NEXT_PUBLIC_APP_NAME=AeroTwin AI
```

---

## Post-Deployment

### 1. Create Admin User

```bash
# Using the seed script (Docker)
docker compose exec api python scripts/create_admin.py

# Or directly (local)
cd backend
python scripts/create_admin.py

# Credentials: admin@aerotwin.ai / AeroTwin@2026!
```

### 2. Set Up GCS Bucket

```bash
# Create bucket for media storage
gsutil mb -p your-project-id gs://aerotwin-media

# Set CORS policy
gsutil cors set infrastructure/storage/cors.json gs://aerotwin-media
```

### 3. Configure DNS

Point your domain to the load balancer or Cloud Run URL.

### 4. Set Up Monitoring

```bash
# Import Grafana dashboard
curl -H "Content-Type: application/json" \
  -X POST \
  -d @infrastructure/grafana/dashboard.json \
  http://localhost:3001/api/dashboards/db
```

### 5. Verify

```bash
# Health check
curl http://localhost:8000/health

# API is accessible
curl http://localhost:8000/api/v1/towers

# Frontend is accessible
curl http://localhost:3000

# Login
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@aerotwin.ai","password":"AeroTwin@2026!"}'
```

---

## Troubleshooting

See [Troubleshooting Guide](troubleshooting.md) for common issues.

### Common Issues

| Problem | Solution |
|---------|----------|
| Port already in use | Change port: `docker compose -p 3001 ...` or edit `docker-compose.yml` |
| Database connection failed | Check `DATABASE_URL` in `.env` |
| Redis connection refused | Ensure Redis is running: `docker compose logs redis` |
| Auth token expired | Login again or refresh token |
| Telemetry not streaming | Check MAVSDK connection string |
| Grafana 503 | Wait 30s for first service discovery |

---

## Next Steps

After successful deployment:

1. Add tower records via the admin panel
2. Configure drone connections
3. Set up notification channels (email, Slack)
4. Import existing inspection data
5. Configure the prediction engine thresholds
6. Set up user roles and permissions

---

For questions, contact **dev@aerotwin.ai** or open a GitHub issue.
