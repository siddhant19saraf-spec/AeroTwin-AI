#!/bin/bash
# AeroTwin AI — Cost Optimization Script
# Analyzes current usage and suggests cost savings.
set -euo pipefail

PROJECT_ID="${1:-aerotwin-prod}"
echo "=== AeroTwin Cost Optimization Report ==="
echo "Project: ${PROJECT_ID}"
echo ""

# Cloud SQL size
echo "--- Cloud SQL ---"
gcloud sql instances list --project="${PROJECT_ID}" \
  --format="table(name, tier, region, state)"

echo ""
echo "--- Idle Cloud Run Revisions ---"
gcloud run revisions list --platform=managed --region=us-central1 \
  --project="${PROJECT_ID}" \
  --filter="status.activeImageCount=0" \
  --format="table(name, status.activeImageCount)"

echo ""
echo "--- Recommendations ---"
echo "1. Use committed-use discounts for predictable workloads"
echo "2. Rightsize Cloud SQL: monitor CPU/memory, use db-custom-2-7680 if <50% utilization"
echo "3. Clean unused Cloud Run revisions (older than 30 revisions)"
echo "4. Use spot/preemptible VMs for batch ML inference workers"
echo "5. Enable GCP committed use discounts (1yr or 3yr)"
echo "6. Set GCS lifecycle policies to transition cold data to Nearline/Archive"
echo "7. Use Cloud Armor to block malicious traffic and reduce Cloud Run bills"
echo ""
echo "To clean old revisions:"
echo "  gcloud run revisions list --region=us-central1 --format='value(name)' |"
echo "  tail -n +31 | xargs -r gcloud run revisions delete --region=us-central1"
