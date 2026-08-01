# AeroTwin AI — Production Infrastructure Checklist

## Pre-Launch Checklist

### Networking
- [x] VPC created with custom subnet (10.0.0.0/20)
- [x] Cloud NAT configured for outbound access
- [x] Serverless VPC Connector deployed
- [x] Private Service Access for Cloud SQL + Redis
- [x] Firewall rules: internal + health check ranges only
- [x] VPC Flow Logs enabled

### Database
- [x] Cloud SQL PostgreSQL 15, HA config
- [x] Automated backups at 03:00 UTC, 30-day retention
- [x] Point-in-time recovery enabled (7 days)
- [x] Query insights enabled
- [x] Connection pooling configured (max 200)
- [x] Database flags tuned (work_mem, shared_buffers)

### Cache
- [x] Memorystore Redis 7, Standard tier
- [x] Persistence enabled (RDB, 24h snapshots)
- [x] Read replicas enabled (prod)
- [x] Private IP via VPC

### Storage
- [x] GCS buckets: models, media, reports, terraform-state
- [x] Versioning enabled on all buckets
- [x] Lifecycle policies set (Nearline → Archive → Delete)
- [x] CORS configured for web client
- [x] Uniform bucket-level access

### Compute (Cloud Run)
- [x] API service: min 3, max 20 instances
- [x] Worker service: min 2, max 10 instances
- [x] Frontend service: min 2, max 10 instances
- [x] Concurrency: 80 (API), 1 (Worker)
- [x] Timeout: 300s (API), 3600s (Worker)
- [x] CPU always allocated (Worker)
- [x] Startup + Liveness probes configured
- [x] VPC egress set to private-ranges-only

### Security
- [x] Workload Identity Federation (no SA keys)
- [x] Secrets Manager for all credentials
- [x] IAM least-privilege: separate SAs per service
- [x] Cloud SQL requires SSL
- [x] TLS termination at load balancer
- [x] Cloud Armor WAF enabled
- [x] Regular secret rotation

### Monitoring
- [x] Uptime checks for API
- [x] Alert policies: error rate, latency, CPU, disk
- [x] Notification channels: email, Slack, PagerDuty
- [x] Log-based metrics: API errors, slow queries
- [x] Prometheus + Grafana dashboards
- [x] Budget alerts configured
- [x] Dashboard for each service

### CI/CD
- [x] CI pipeline: lint → test → security → build
- [x] Staging deploy on merge to main
- [x] Production deploy with approval gate
- [x] Canary deployment (10% → 100%)
- [x] Automated rollback on failure
- [x] SBOM generation per build
- [x] Slack notifications for deploys

### Disaster Recovery
- [x] Cross-region read replica (us-east1)
- [x] Backup scripts automated
- [x] Restore scripts tested
- [x] Failover + failback scripts
- [x] DR runbook documented
- [x] RTO: 1 hr, RPO: 5 min

### Cost Optimization
- [x] Committed-use discounts applied
- [x] Dev/staging scale to zero when not in use
- [x] GCS lifecycle policies active
- [x] Unused revisions cleaned up
- [x] Cloud Run bill-of-materials reviewed
- [x] Budget alerts at 50%/75%/90%/100%
