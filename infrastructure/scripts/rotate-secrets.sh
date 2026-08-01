#!/bin/bash
# AeroTwin AI — Secret Rotation Script
# Rotates DB password, API keys, JWT secrets, and the field-encryption key.
set -euo pipefail

ENVIRONMENT="${1:-production}"
PROJECT_ID="${2:-aerotwin-prod}"

echo "=== AeroTwin Secret Rotation: ${ENVIRONMENT} ==="
echo ""

rotate_db_password() {
  echo "[1/4] Rotating database password..."
  NEW_PASS=$(openssl rand -base64 32)

  # Update Cloud SQL user password
  gcloud sql users set-password aerotwin \
    --instance="${ENVIRONMENT}-aerotwin-db" \
    --password="${NEW_PASS}" \
    --project="${PROJECT_ID}"

  # Update Secret Manager
  DATABASE_URL="postgresql+asyncpg://aerotwin:${NEW_PASS}@localhost:5432/aerotwin?host=/cloudsql/${PROJECT_ID}:us-central1:${ENVIRONMENT}-aerotwin-db"
  echo -n "${DATABASE_URL}" | gcloud secrets versions add aerotwin-db-url \
    --data-file=- \
    --project="${PROJECT_ID}"

  echo "  DB password rotated."
}

rotate_jwt_secret() {
  echo "[2/4] Rotating JWT secret..."
  NEW_SECRET=$(openssl rand -base64 64)
  echo -n "${NEW_SECRET}" | gcloud secrets versions add aerotwin-jwt-secret \
    --data-file=- \
    --project="${PROJECT_ID}"
  echo "  JWT secret rotated."
}

rotate_api_keys() {
  echo "[3/4] Rotating API keys..."
  NEW_KEY=$(openssl rand -hex 32)
  echo -n "${NEW_KEY}" | gcloud secrets versions add aerotwin-api-key \
    --data-file=- \
    --project="${PROJECT_ID}"
  echo "  API key rotated."
}

rotate_field_encryption_key() {
  echo "[4/4] Rotating field-encryption key (Fernet)..."
  # A Fernet key is a urlsafe-base64 encoded 32-byte value.
  NEW_KEY=$(openssl rand -base64 32 | tr '+/' '-_' | tr -d '=')
  PREVIOUS=$(gcloud secrets versions access latest \
    --secret="aerotwin-field-encryption-key" \
    --project="${PROJECT_ID}" 2>/dev/null || echo "")

  echo -n "${NEW_KEY}" | gcloud secrets versions add aerotwin-field-encryption-key \
    --data-file=- \
    --project="${PROJECT_ID}"

  echo "  Field-encryption key rotated (new version added to Secret Manager)."
  if [[ -n "${PREVIOUS}" ]]; then
    echo ""
    echo "  NOTE: existing ciphertext stays decryptable only if the service is"
    echo "  deployed with:"
    echo "    FIELD_ENCRYPTION_KEY=${NEW_KEY}"
    echo "    FIELD_ENCRYPTION_PREVIOUS_KEYS=${PREVIOUS}"
    echo "  After the new version is live, re-encrypt existing rows, then"
    echo "  drop the previous key from FIELD_ENCRYPTION_PREVIOUS_KEYS."
  fi
}

read -p "Rotate secrets for ${ENVIRONMENT}? Services will need redeployment. [y/N] " -n 1 -r
echo ""
if [[ "${REPLY}" =~ ^[Yy]$ ]]; then
  rotate_db_password
  rotate_jwt_secret
  rotate_api_keys
  rotate_field_encryption_key
  echo ""
  echo "Secrets rotated. Redeploy services to pick up changes:"
  echo "  gcloud run services update-traffic aerotwin-${ENVIRONMENT}-api --region=us-central1 --to-latest"
fi
