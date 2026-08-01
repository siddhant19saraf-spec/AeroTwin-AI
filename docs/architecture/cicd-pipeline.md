# AeroTwin AI — CI/CD Pipeline

## Pipeline Overview

```
PR → CI (lint, test, security, build) → Merge to main
                                            │
                              Deploy Staging (auto)
                                            │
                              Deploy Production (manual + gate)
```

## Workflows

### 1. CI (`ci.yml`)

**Trigger**: PR to `main`/`develop` or push to `develop`

| Stage | Action | Time |
|-------|--------|------|
| lint | Ruff lint+format, MyPy, ESLint | 2 min |
| test | Pytest with coverage (80% min), frontend build | 8 min |
| security | pip-audit, TruffleHog secrets, ZAP baseline | 3 min |
| build | Docker build + push to Artifact Registry, SBOM generation | 5 min |
| **Total** | | **~18 min** |

### 2. Deploy Staging (`deploy-staging.yml`)

**Trigger**: Push to `main`

| Stage | Action |
|-------|--------|
| auth | Workload Identity Federation |
| build | Docker build + push (all services) |
| migrate | alembic upgrade head via Cloud Build |
| deploy | Cloud Run deploy (no-traffic) |
| traffic | Migrate 100% to new revision |
| smoke | Health check + curl test |
| notify | Slack notification |

### 3. Deploy Production (`deploy-production.yml`)

**Trigger**: Manual (`workflow_dispatch`)

```
  ┌──────────────┐
  │ Approval Gate │  ← GitHub Environments
  └──────┬───────┘
         ▼
  ┌──────────────┐
  │  Canary 10%  │  ← 5-minute monitoring window
  └──────┬───────┘
         ▼
  ┌──────────────┐
  │  Promote 100%│  ← Full rollout
  └──────┬───────┘
         ▼
  ┌──────────────┐
  │   Smoke Test  │
  └──────┬───────┘
         ├── Success → Notify
         └── Failure → Rollback
```

## Rollback Strategy

- **Automatic**: Rollback to previous revision if smoke tests fail
- **Manual**: `gcloud run services update-traffic --to-revisions=PREV=100`
- **DB**: Cloud SQL point-in-time recovery within 7-day window
- **Canary**: Cut canary traffic if error rate > 5% in monitoring window

## Artifact Flow

```
Git Commit → Docker Build → Artifact Registry → Cloud Run / GKE
                  │
            SBOM (SPDX) → Artifact Storage
```

## Security Gates

1. **PR**: Secrets scan (TruffleHog), dep audit (pip-audit), lint
2. **Staging**: DAST (ZAP), runtime security monitoring
3. **Production**: Manual approval, canary, automated rollback
