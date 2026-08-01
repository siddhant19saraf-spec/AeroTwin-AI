#!/bin/bash
# AeroTwin AI — Disaster Recovery Failover Script
# Manually triggers failover from primary region to disaster recovery region.
set -euo pipefail

PRIMARY_REGION="${1:-us-central1}"
DR_REGION="${2:-us-east1}"
ENVIRONMENT="${3:-production}"
PROJECT_ID="${4:-aerotwin-prod}"

echo "=== AeroTwin Disaster Recovery Failover ==="
echo "Primary:   ${PRIMARY_REGION}"
echo "DR:        ${DR_REGION}"
echo "Project:   ${PROJECT_ID}"
echo ""

read -p "Trigger failover from ${PRIMARY_REGION} to ${DR_REGION}? [y/N] " -n 1 -r
echo ""
if [[ ! "${REPLY}" =~ ^[Yy]$ ]]; then
  echo "Failover cancelled."
  exit 0
fi

echo "[1/4] Promoting DR database..."
gcloud sql instances promote-replica \
  "${ENVIRONMENT}-aerotwin-db-dr" \
  --project="${PROJECT_ID}" \
  --quiet

echo "[2/4] Waiting for database promotion..."
sleep 30

DR_CONNECTION=$(gcloud sql instances describe "${ENVIRONMENT}-aerotwin-db-dr" \
  --project="${PROJECT_ID}" \
  --format="value(connectionName)")

echo "[3/4] Deploying API in DR region..."
gcloud run deploy "aerotwin-${ENVIRONMENT}-api" \
  --image="us-central1-docker.pkg.dev/${PROJECT_ID}/aerotwin/api:latest" \
  --region="${DR_REGION}" \
  --update-env-vars="DATABASE_URL=postgresql+asyncpg://aerotwin@localhost:5432/aerotwin?host=/cloudsql/${DR_CONNECTION}" \
  --platform=managed \
  --project="${PROJECT_ID}"

echo "[4/4] Updating DNS to DR region..."
# Update Cloud DNS record
gcloud dns record-sets update api.aerotwin.ai \
  --type=A \
  --ttl=60 \
  --rrdatas="$(gcloud compute addresses describe aerotwin-dr-ingress-ip --region=${DR_REGION} --format='value(address)')" \
  --zone=aerotwin-zone \
  --project="${PROJECT_ID}"

echo ""
echo "=== Failover to ${DR_REGION} complete ==="
echo "Monitor: curl https://api.aerotwin.ai/api/v1/health/ready"
echo "To fail back, run: ./scripts/failback.sh ${DR_REGION} ${PRIMARY_REGION}"
