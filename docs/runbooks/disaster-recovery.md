# AeroTwin AI — Disaster Recovery Plan

## Backup Strategy

### Database Backups
| Type | Frequency | Retention | Method |
|------|-----------|-----------|--------|
| Full | Daily | 30 days | pg_dump to GCS |
| WAL | Continuous | 7 days | Archive to GCS |
| Logical | Weekly | 90 days | pg_dumpall |

### Configuration Backups
- Environment variables: Secret Manager (GCP)
- Terraform state: GCS bucket (versioned)
- Application configs: Git (version-controlled)

### Application Backups
- Container images: Container Registry (immutable tags)
- Uploaded images: GCS with versioning
- Code: Git repository (all branches)

## Restore Procedures

### Full Database Restore
1. Stop all services
2. Create emergency backup of current state
3. Restore from latest full backup:
   ```bash
   pg_restore -h $DB_HOST -U $DB_USER -d $DB_NAME -v latest_backup.dump
   ```
4. Apply WAL logs to current point:
   ```bash
   pg_wal_replay --target-time "$RESTORE_TIME"
   ```
5. Run data integrity checks
6. Restart services (API → Workers → Frontends)
7. Verify health endpoints

### Point-in-Time Recovery
```bash
# Identify target recovery time
# Restore to new instance
pg_restore -h $RECOVERY_HOST -U $DB_USER -d $DB_NAME \
  --target-time "2026-07-25 14:30:00 UTC" \
  latest_backup.dump
# Verify data at target time
# Promote recovery instance to primary
```

### Configuration Recovery
1. Restore environment from Secret Manager
2. Run Terraform to reconcile infrastructure:
   ```bash
   terraform init
   terraform plan
   terraform apply
   ```
3. Verify all services start correctly

## Incident Response

| Severity | Response Time | Escalation |
|----------|--------------|------------|
| P0 (Critical) | 15 min | VP Engineering |
| P1 (High) | 30 min | Engineering Lead |
| P2 (Medium) | 2 hours | Team Lead |
| P3 (Low) | 24 hours | On-call Engineer |

### Incident Playbook
1. **Detect**: Monitoring alerts or user reports
2. **Triage**: Assess severity and impact
3. **Mitigate**: Apply hotfix, rollback, or redirect traffic
4. **Resolve**: Deploy permanent fix
5. **Review**: Post-mortem within 48 hours

## Runbooks by Scenario

### API Service Down
1. Check Cloud Run logs for crash reason
2. Verify database connectivity
3. Check recent deployments for regression
4. Rollback to last known good revision:
   ```bash
   gcloud run revisions list --service aerotwin-api
   gcloud run deploy aerotwin-api --revision=previous
   ```
5. Verify health endpoint returns 200

### Database Connection Exhaustion
1. Identify blocking queries:
   ```sql
   SELECT pid, state, wait_event, query FROM pg_stat_activity;
   ```
2. Terminate idle connections:
   ```sql
   SELECT pg_terminate_backend(pid) WHERE state = 'idle';
   ```
3. Scale connection pool if needed
4. Review application connection pool settings

### Queue Backlog
1. Check Celery worker health
2. Increase worker concurrency:
   ```bash
   celery -A app.workers worker --concurrency=8
   ```
3. Purge failed tasks:
   ```bash
   celery -A app.workers purge
   ```
4. Replay DLQ messages after fix
