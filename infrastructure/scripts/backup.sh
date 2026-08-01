#!/bin/bash
# AeroTwin AI — Database Backup Script
set -euo pipefail

ENVIRONMENT="${1:-production}"
PROJECT_ID="${2:-aerotwin-prod}"
INSTANCE="${ENVIRONMENT}-aerotwin-db"
DATABASE="aerotwin"
BACKUP_DIR="./backups/${ENVIRONMENT}/$(date +%Y-%m-%d)"
RETENTION_DAYS=90

echo "=== AeroTwin Backup: ${ENVIRONMENT} ==="
echo "Project: ${PROJECT_ID}, Instance: ${INSTANCE}"
echo ""

# Create backup directory
mkdir -p "${BACKUP_DIR}"

# 1. Export database using gcloud
echo "[1/4] Exporting database..."
gcloud sql export sql "${INSTANCE}" \
  "gs://${PROJECT_ID}-backups/${ENVIRONMENT}/$(date +%Y%m%d-%H%M%S)-${DATABASE}.sql.gz" \
  --project="${PROJECT_ID}" \
  --database="${DATABASE}" \
  --offload

echo "[2/4] Downloading backup..."
gsutil cp \
  "gs://${PROJECT_ID}-backups/${ENVIRONMENT}/$(date +%Y%m%d-%H%M%S)-${DATABASE}.sql.gz" \
  "${BACKUP_DIR}/"

# 2. Export Redis RDB snapshot
echo "[3/4] Backing up Redis..."
REDIS_INSTANCE="${ENVIRONMENT}-aerotwin-redis"
gcloud redis instances export "${REDIS_INSTANCE}" \
  "gs://${PROJECT_ID}-backups/${ENVIRONMENT}/redis-$(date +%Y%m%d-%H%M%S).rdb" \
  --region=us-central1 \
  --project="${PROJECT_ID}"

# 3. Clean old backups
echo "[4/4] Cleaning backups older than ${RETENTION_DAYS} days..."
find ./backups -type f -mtime "+${RETENTION_DAYS}" -delete
gsutil lifecycle set - <<EOF
{
  "rule": [
    {
      "action": {"type": "Delete"},
      "condition": {"age": ${RETENTION_DAYS}}
    }
  ]
}
EOF
gsutil lifecycle set /dev/stdin "gs://${PROJECT_ID}-backups"

echo ""
echo "=== Backup complete: ${BACKUP_DIR} ==="
