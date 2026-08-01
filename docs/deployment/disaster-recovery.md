# AeroTwin AI — Disaster Recovery Plan

## RTO / RPO Targets

| Category | RTO | RPO | Priority |
|----------|-----|-----|----------|
| Application outage | 15 min | — | P0 |
| Database corruption | 2 hr | 15 min (PITR) / 1 day (backup) | P0 |
| Region failure | 1 hr | 5 min | P0 |
| Data loss (media) | 4 hr | 1 day | P1 |
| Credential compromise | 30 min | — | P0 |
| DDoS / WAF bypass | 15 min | — | P0 |

## Backup Schedule

| Resource | Frequency | Retention | Method |
|----------|-----------|-----------|--------|
| PostgreSQL | Daily (03:00 UTC) | 30 days | Cloud SQL automated backup |
| Transaction logs | Continuous | 7 days | PITR |
| Redis | Daily | 7 days | Memorystore RDB export |
| GCS buckets | Continuous | 90 days | Object versioning |
| Terraform state | On apply | 365 days | GCS versioning |

## Failure Scenarios

### 1. Application Crash (Pod / Container Crash)

**Symptoms**: 502 errors, increased restart count, health check failures

**Steps**:
1. Check logs: `gcloud logging read "resource.type=cloud_run_revision AND severity>=ERROR"`
2. Rollback: `gcloud run services update-traffic aerotwin-api --region=us-central1 --to-revisions=REV=100`
3. Debug: Check recent deployment, config changes, dependency issues
4. Hotfix: Create PR, merge, deploy through pipeline

### 2. Database Failure

**Symptoms**: Connection errors, slow queries, replication lag

**Steps**:
1. Check Cloud SQL dashboard: CPU, memory, disk, connections
2. Run `EXPLAIN ANALYZE` on slow queries via pg_stat_statements
3. Scale: `gcloud sql instances patch aerotwin-prod-db --cpu=8 --memory=30720Mi`
4. PITR: `gcloud sql instances restore-backup aerotwin-prod-db --backup-run-id=ID`
5. Failover: Promote read replica if primary is unhealthy

### 3. Regional Outage

**Symptoms**: Entire GCP region unavailable, DNS fails over

**Steps**: Run `./infrastructure/scripts/failover.sh`

```bash
# From ops workstation
./infrastructure/scripts/failover.sh us-central1 us-east1 production aerotwin-prod
```

### 4. Security Incident (Breach)

**Symptoms**: Suspicious activity, credential leak, unauthorized access

**Steps**:
1. Rotate all secrets: `./infrastructure/scripts/rotate-secrets.sh`
2. Revoke compromised IAM keys
3. Audit Cloud Audit Logs
4. Restore from last known good backup
5. Notify security team and affected users

### 5. Data Corruption

**Symptoms**: Incorrect data, validation failures, application errors

**Steps**:
1. Stop writes: set Cloud SQL to read-only
2. Identify corruption window
3. Restore to point before corruption: PITR
4. Export corrupted data for forensic analysis
5. Resume writes after validation

## Backup Verification

Weekly automated restore tests:

```bash
# Restore to a new instance
gcloud sql instances clone aerotwin-prod-db aerotwin-prod-db-restore-test \
  --point-in-time="$(date -u -d '1 hour ago' +%Y-%m-%dT%H:%M:%SZ)"

# Run validation queries
gcloud sql databases list --instance=aerotwin-prod-db-restore-test

# Clean up
gcloud sql instances delete aerotwin-prod-db-restore-test --quiet
```

## Incident Communication

1. **Detect**: Cloud Monitoring alert → PagerDuty/Opsgenie
2. **Acknowledge**: Within 5 minutes (P0) or 15 minutes (P1)
3. **Communicate**: Status page update → Slack #incidents
4. **Mitigate**: Execute runbook, rollback, or failover
5. **Resolve**: Verify health check → update status
6. **Post-mortem**: Within 48 hours, document timeline + fix
