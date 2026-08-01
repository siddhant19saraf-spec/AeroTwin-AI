#!/bin/bash
# AeroTwin AI — Database Restore Script
# Usage: ./restore.sh <backup-file.sql.gz> [environment] [project-id]
set -euo pipefail

BACKUP_FILE="${1:-}"
ENVIRONMENT="${2:-production}"
PROJECT_ID="${3:-aerotwin-prod}"
INSTANCE="${ENVIRONMENT}-aerotwin-db"
DATABASE="aerotwin"

if [[ -z "${BACKUP_FILE}" ]]; then
  echo "Usage: $0 <backup-file.sql.gz> [environment] [project-id]"
  echo "Available backups:"
  ls -1 ./backups/${ENVIRONMENT}/*/
  exit 1
fi

if [[ ! -f "${BACKUP_FILE}" ]]; then
  echo "Error: Backup file not found: ${BACKUP_FILE}"
  exit 1
fi

echo "=== AeroTwin Restore: ${ENVIRONMENT} ==="
echo "Project: ${PROJECT_ID}, Instance: ${INSTANCE}"
echo "Backup file: ${BACKUP_FILE}"
echo ""

read -p "WARNING: This will overwrite the ${ENVIRONMENT} database. Continue? [y/N] " -n 1 -r
echo ""
if [[ ! "${REPLY}" =~ ^[Yy]$ ]]; then
  echo "Restore cancelled."
  exit 0
fi

# Upload backup to GCS
echo "[1/3] Uploading backup to GCS..."
BUCKET="gs://${PROJECT_ID}-backups/${ENVIRONMENT}/restore-$(date +%Y%m%d-%H%M%S).sql.gz"
gsutil cp "${BACKUP_FILE}" "${BUCKET}"

# Import into Cloud SQL
echo "[2/3] Importing database (this may take several minutes)..."
gcloud sql import sql "${INSTANCE}" "${BUCKET}" \
  --project="${PROJECT_ID}" \
  --database="${DATABASE}" \
  --quiet

# Verify
echo "[3/3] Verifying restore..."
gcloud sql databases list --instance="${INSTANCE}" --project="${PROJECT_ID}"
echo ""
echo "Restore complete. Verify application health:"
echo "  curl https://api.aerotwin.ai/api/v1/health/ready"
