#!/bin/bash
# AeroTwin AI — Disaster Recovery Failback Script
# Reverses a failover, returning traffic to the primary region.
set -euo pipefail

DR_REGION="${1:-us-east1}"
PRIMARY_REGION="${2:-us-central1}"
ENVIRONMENT="${3:-production}"
PROJECT_ID="${4:-aerotwin-prod}"

echo "=== AeroTwin Disaster Recovery Failback ==="
echo "Current DR: ${DR_REGION}"
echo "Target:     ${PRIMARY_REGION}"
echo ""

read -p "Fail back from ${DR_REGION} to ${PRIMARY_REGION}? [y/N] " -n 1 -r
echo ""
if [[ ! "${REPLY}" =~ ^[Yy]$ ]]; then
  echo "Failback cancelled."
  exit 0
fi

echo "[1/4] Creating replica in primary region..."
gcloud sql instances create "${ENVIRONMENT}-aerotwin-db" \
  --master-instance-name="${ENVIRONMENT}-aerotwin-db-dr" \
  --region="${PRIMARY_REGION}" \
  --project="${PROJECT_ID}" \
  --quiet

echo "[2/4] Promoting primary database..."
sleep 30
gcloud sql instances promote-replica \
  "${ENVIRONMENT}-aerotwin-db" \
  --project="${PROJECT_ID}" \
  --quiet

echo "[3/4] Deploying API in primary region..."
gcloud run deploy "aerotwin-${ENVIRONMENT}-api" \
  --image="us-central1-docker.pkg.dev/${PROJECT_ID}/aerotwin/api:latest" \
  --region="${PRIMARY_REGION}" \
  --platform=managed \
  --project="${PROJECT_ID}"

echo "[4/4] Updating DNS to primary region..."
gcloud dns record-sets update api.aerotwin.ai \
  --type=A \
  --ttl=60 \
  --rrdatas="$(gcloud compute addresses describe aerotwin-ingress-ip --region=${PRIMARY_REGION} --format='value(address)')" \
  --zone=aerotwin-zone \
  --project="${PROJECT_ID}"

echo ""
echo "=== Failback to ${PRIMARY_REGION} complete ==="
