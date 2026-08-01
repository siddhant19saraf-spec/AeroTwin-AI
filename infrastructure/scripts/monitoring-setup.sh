#!/bin/bash
# AeroTwin AI — Monitoring & Alerting Setup
# Configures dashboards, alerting channels, and uptime checks.
set -euo pipefail

PROJECT_ID="${1:-aerotwin-prod}"
ENVIRONMENT="${2:-production}"

echo "=== AeroTwin Monitoring Setup ==="
echo ""

echo "[1/6] Creating notification channels..."
gcloud beta monitoring channels create \
  --display-name="Email: ops@aerotwin.ai" \
  --type=email \
  --channel-labels=email_address=ops@aerotwin.ai \
  --project="${PROJECT_ID}"

echo "[2/6] Creating uptime checks..."
gcloud monitoring uptime create \
  --resource-type=url \
  --display-name="API Health Check" \
  --host="api.aerotwin.ai" \
  --path="/api/v1/health/live" \
  --period=60 \
  --project="${PROJECT_ID}"

echo "[3/6] Creating alert policies..."
# API Error Rate
gcloud alpha monitoring policies create \
  --display-name="API Error Rate > 5%" \
  --condition-display-name="Error rate threshold" \
  --condition-filter='metric.type="run.googleapis.com/request_count" AND resource.labels.service_name="aerotwin-production-api"' \
  --condition-threshold-value=0.05 \
  --condition-threshold-duration=300s \
  --condition-aggregation-alignment=60s \
  --condition-aggregation-per-series=ALIGN_RATE \
  --condition-aggregation-cross-series=REDUCE_SUM \
  --notification-channels=projects/${PROJECT_ID}/notificationChannels/1 \
  --project="${PROJECT_ID}"

echo "[4/6] Configuring log-based metrics..."
gcloud logging metrics create aerotwin-api-errors \
  --description="API 5xx errors" \
  --log-filter='resource.type="cloud_run_revision" AND severity>=ERROR AND http_request.status>=500' \
  --project="${PROJECT_ID}"

echo "[5/6] Setting up budget alerts..."
gcloud billing budgets create \
  --display-name="AeroTwin Monthly Budget" \
  --budget-amount=5000USD \
  --threshold-rules=percent=0.5,percent=0.75,percent=0.9,percent=1.0 \
  --notifications-rule-pubsub-topics=aerotwin-budget-alerts \
  --project="${PROJECT_ID}"

echo "[6/6] Enabling VPC Flow Logs..."
gcloud compute networks subnets update "${ENVIRONMENT}-aerotwin-subnet" \
  --enable-flow-logs \
  --flow-logs-aggregation-interval=INTERVAL_5_SEC \
  --flow-logs-sample-rate=0.5 \
  --region=us-central1 \
  --project="${PROJECT_ID}"

echo ""
echo "Monitoring setup complete."
