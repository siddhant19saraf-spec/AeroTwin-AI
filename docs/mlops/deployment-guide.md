# MLOps Deployment Guide (Phase D13)

## 1. Database Migration

The lifecycle layer adds seven tables (`ml_models`, `ml_datasets`,
`training_jobs`, `ml_model_deployments`, `ml_prediction_metrics`,
`ml_prediction_feedback`, `ml_model_explanations`).

```bash
cd backend
alembic upgrade head          # applies 0006 → 0007_mlops
alembic current               # verify
```

Downgrade: `alembic downgrade 0006` drops the MLOps tables.

## 2. Backend Startup

Nothing extra to configure — the `/api/v1/mlops` router is registered by
`app/api/v1/router.py`, and all services are constructed per-request over
the standard `get_db_session` dependency.

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Smoke checks:

```bash
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/v1/mlops/models
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/v1/mlops/datasets
```

## 3. Permissions

The `ml:*` permission set (see `docs/mlops/architecture.md` RBAC matrix) is
seeded via `app/security/rbac.py` `ROLE_PERMISSIONS`. Users with
`operations_manager`, `admin`, or `super_admin` roles can manage the full
lifecycle out of the box; `field_engineer`/`inspector` can submit feedback;
`executive`/`auditor` get read-only access.

## 4. Model Artifacts

- Artifact URIs are metadata pointers (e.g. `mlartifacts/<name>/<version>/metadata.json`)
  written by the training pipeline.
- For GPU vision models, register weights from the existing vision engine
  (e.g. `backend/yolov8n.pt`) with `POST /api/v1/mlops/models`; versioned
  artifacts should live in GCS for production:
  `gs://aerotwin-models/<name>/<version>/`.

## 5. Vertex AI Compatibility

The pipeline is backend-agnostic by design:

- `TrainingService` delegates algorithm-level training to the existing
  `ModelTrainer` and records metrics/artifacts; swap the training step with a
  Vertex AI custom job (`aiplatform.CustomContainerTrainingJob`) and persist
  the returned artifact URI back to the same `training_jobs`/`ml_models`
  rows.
- Monitoring works from live telemetry: push per-inference latency/errors via
  `POST /api/v1/mlops/monitoring/inferences`, run `POST .../check` on a
  schedule (Cloud Scheduler → Cloud Run), and alert on `critical` findings.
- Batch inference: resolve the serving model with
  `GET /api/v1/mlops/deployments/resolve?family=prediction` and fan out to
  workers; canary/A-B routing is hash-deterministic, so batch partitions can
  be routed consistently by key.

## 6. Frontend

```bash
cd frontend
npm run dev
```

The **MLOps** item in the sidebar opens `/dashboard/mlops`. The page is
serverless-compatible (all data via the API client); no build-time changes
are required.

## 7. ADK Agents

`mlops_advisor` (Google ADK `LlmAgent`) is available at
`POST /api/v1/mlops/agent/query` with the tools `request_model`,
`list_models`, `evaluate_predictions`, `compare_models`,
`recommend_retraining`. Without `GOOGLE_API_KEY`/`GOOGLE_GENAI_API_KEY`/
`GOOGLE_CLOUD_PROJECT` it answers from a deterministic registry summary, so
the endpoint never hangs or fails.

## 8. Operations

| Activity | Where |
|----------|-------|
| Version datasets from new inspection data | `POST /api/v1/mlops/datasets` (+ examples) |
| Submit + run training | `POST /api/v1/mlops/training/jobs` then `/run` |
| Evaluate & compare candidates | `GET /models/{id}/evaluate`, `POST /models/compare` |
| Promote to production | `PATCH /models/{id}/state` (or stable deploy) |
| Canary / A-B rollout | `POST /api/v1/mlops/deployments` with `strategy` + `traffic_percentage` |
| Rollback | `POST /api/v1/mlops/models/{id}/rollback` |
| Drift checks | `POST /api/v1/mlops/monitoring/models/{id}/check` |
| Feedback ingestion | `POST /api/v1/mlops/feedback` |

## 9. Known Notes

- Training runs synchronously in the request handler (deterministic trainer);
  for long-running production training, move `run_job` onto the existing
  Celery queue and poll job status.
- In-memory monitoring windows reset on process restart; persisted
  `ml_prediction_metrics` history is retained in PostgreSQL.
- The canary candidate must be in `staging`; `deploy` requires an existing
  production baseline for the family.
