# AeroTwin AI — Production Deployment Guide

## Prerequisites

- GCP project with billing enabled
- Required APIs: Cloud Run, Cloud SQL, Memorystore, GCS, Secret Manager,
  Cloud Build, Artifact Registry, Cloud DNS, Cloud Monitoring
- Terraform >= 1.6, gcloud CLI, Docker, Helm >= 3.15 (for GKE), kubectl
- GitHub repository with Actions enabled

## 1. Initial Infrastructure Setup

```bash
# Set environment
export PROJECT_ID=aerotwin-prod
export REGION=us-central1

# Authenticate
gcloud auth login
gcloud config set project $PROJECT_ID

# Enable required APIs
gcloud services enable \
  run.googleapis.com \
  sqladmin.googleapis.com \
  redis.googleapis.com \
  storage.googleapis.com \
  secretmanager.googleapis.com \
  cloudbuild.googleapis.com \
  artifactregistry.googleapis.com \
  dns.googleapis.com \
  monitoring.googleapis.com \
  compute.googleapis.com \
  --project=$PROJECT_ID

# Create Terraform state bucket
gsutil mb -l $REGION gs://aerotwin-terraform-state

# Apply infrastructure (VPC, Cloud SQL, Memorystore, GCS, Artifact Registry,
# Secret Manager, IAM, Cloud Run, optional GKE, monitoring)
cd infrastructure/terraform/environments/prod
terraform init
terraform plan -out=tfplan
terraform apply tfplan
```

The Terraform run provisions:
- `modules/networking` — VPC, private subnet, Cloud NAT, firewalls
- `modules/database` — Cloud SQL (PostgreSQL 15) + Memorystore Redis
- `modules/storage` — GCS buckets (models/media/reports) + Cloud CDN backend bucket
- `modules/registry` — Artifact Registry Docker repository + IAM
- `modules/secrets` — Secret Manager secrets (app secret key) + accessor IAM
- `modules/iam` — per-workload service accounts (least privilege)
- `modules/compute` — Cloud Run API/worker (+ optional GKE with cluster autoscaling)
- `modules/monitoring` — Cloud Monitoring alert policies

## 2. Configure Secrets

Core secrets are created by Terraform (`modules/secrets`). Rotate or provision
out-of-band secrets with:

```bash
# Database URL (output from Terraform)
echo -n "postgresql+asyncpg://aerotwin:PASS@localhost:5432/aerotwin?host=/cloudsql/$PROJECT_ID:$REGION:aerotwin-prod-db" | \
  gcloud secrets create aerotwin-db-url --data-file=-

# JWT secret
openssl rand -base64 64 | \
  gcloud secrets create aerotwin-jwt-secret --data-file=-

# API keys
openssl rand -hex 32 | \
  gcloud secrets create aerotwin-api-key --data-file=-
```

Key rotation: `infrastructure/scripts/rotate-secrets.sh` creates a new version
(Secret Manager keeps all versions; roll back by re-enabling a previous version).

## 3. Configure GitHub Secrets

| Secret | Value |
|--------|-------|
| `GCP_PROJECT_ID` | `aerotwin-prod` |
| `GCP_WIF_PROVIDER` | Workload Identity Federation provider ID |
| `GCP_DEPLOY_SA` | `deploy@aerotwin-prod.iam.gserviceaccount.com` (Artifact Registry writer) |
| `SLACK_WEBHOOK` | Slack webhook URL for notifications |

## 4. DNS Setup

```bash
# Create managed zone
gcloud dns managed-zones create aerotwin-zone \
  --dns-name=aerotwin.ai \
  --description="AeroTwin production"

# Add records
gcloud dns record-sets create api.aerotwin.ai \
  --zone=aerotwin-zone --type=A --ttl=300 \
  --rrdatas="$(gcloud compute addresses describe aerotwin-ingress-ip --region=$REGION --format='value(address)')"

gcloud dns record-sets create app.aerotwin.ai \
  --zone=aerotwin-zone --type=A --ttl=300 \
  --rrdatas="$(gcloud compute addresses describe aerotwin-ingress-ip --region=$REGION --format='value(address)')"
```

## 5. Deploy Application

### 5a. Cloud Run (default)

```bash
# Via GitHub Actions (recommended):
# 1. Push to main → CI builds + scans images, deploys to staging
# 2. Manual trigger: Deploy Production workflow — approval gate → canary 10%
#    → promote to 100% → smoke tests → automatic rollback on failure

# Or manually:
gcloud run deploy aerotwin-api --image=$REGION-docker.pkg.dev/$PROJECT_ID/aerotwin/api:latest \
  --region=$REGION --platform=managed

gcloud run deploy aerotwin-worker --image=$REGION-docker.pkg.dev/$PROJECT_ID/aerotwin/worker:latest \
  --region=$REGION --platform=managed

gcloud run deploy aerotwin-frontend --image=$REGION-docker.pkg.dev/$PROJECT_ID/aerotwin/frontend:latest \
  --region=$REGION --platform=managed
```

### 5b. GKE via Helm (optional, enable_gke=true)

```bash
# Provision GKE via Terraform, then deploy the chart:
gcloud container clusters get-credentials aerotwin-prod-gke --region=$REGION --project=$PROJECT_ID
kubectl create namespace aerotwin

# Create required secrets (from Secret Manager):
kubectl -n aerotwin create secret generic aerotwin-api-secrets --from-literal=SECRET_KEY=$(gcloud secrets versions access latest --secret=aerotwin-jwt-secret)
kubectl -n aerotwin create secret generic aerotwin-db-secrets --from-literal=database_url=$(gcloud secrets versions access latest --secret=aerotwin-db-url)
kubectl -n aerotwin create secret generic aerotwin-redis-secrets --from-literal=redis_url=redis://<memorystore-ip>:6379

# Apply network policies (default-deny, zero-trust):
kubectl apply -f infrastructure/k8s/security/network-policies.yml

# Install the chart:
helm upgrade --install aerotwin infrastructure/helm/aerotwin \
  --namespace aerotwin \
  --set global.imageTag=<commit-sha> \
  --set global.registry=$REGION-docker.pkg.dev/$PROJECT_ID/aerotwin
```

The chart renders: API/frontend/worker Deployments + Services, HPAs
(CPU/memory/queue-based autoscaling), GCE Ingress + FrontendConfig + HTTPS
redirect, and the same NetworkPolicies. Override via `values.yaml` or `-f`.

## 6. Verify Deployment

```bash
# Health checks
curl https://api.aerotwin.ai/api/v1/health/live
curl https://api.aerotwin.ai/api/v1/health/ready

# Full system check
curl https://api.aerotwin.ai/api/v1/health
```

## 7. Post-Deployment

- Configure Cloud Armor WAF rules (attach to the CDN backend bucket via
  `edge_security_policy_id` in `modules/storage`)
- Cloud CDN is pre-provisioned for the media bucket
  (`modules/storage` → `google_compute_backend_bucket.media_cdn`)
- Set up budget alerts
- Configure PagerDuty/Opsgenie integration
- Run initial load test
- Verify monitoring dashboards (Prometheus/Grafana/OTel in
  `infrastructure/k8s/monitoring`)

## 8. Backup & Disaster Recovery

- Cloud SQL: automated backups (30 retained) + PITR (7 days) — see
  `docs/runbooks/disaster-recovery.md`
- GCS buckets: versioning enabled (models/media/reports)
- Terraform state: versioned GCS bucket `aerotwin-terraform-state`
- Failover/failback scripts: `infrastructure/scripts/failover.sh`, `failback.sh`
