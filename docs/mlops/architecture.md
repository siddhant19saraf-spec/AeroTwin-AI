# MLOps & Model Lifecycle — Architecture (Phase D13)

## Overview

AeroTwin AI's MLOps layer turns the platform's ML capabilities (vision
detection, predictive maintenance, RUL estimation, classification) into a
governed enterprise lifecycle: datasets are versioned, models are trained and
evaluated through a pipeline, approved versions are deployed with stable,
canary, and A-B routing, production quality is monitored for drift, every
prediction can be explained, and human feedback closes the loop.

The design intentionally reuses the existing prediction and vision engines
(app.predict, app.vision) as training/inference backends and adds a thin,
persistent lifecycle layer on top. **No existing architecture was redesigned.**

## Success Chain

```
new inspection data
      ↓
datasets updated (versioned, checksums)
      ↓
model retrained (pipeline: validate → train → evaluate → package)
      ↓
model evaluated (quality score, metrics)
      ↓
performance compared (side-by-side verdicts)
      ↓
approved model deployed (stable → canary → A/B → full)
      ↓
monitoring detects drift (PSI, class shift, accuracy, latency, errors)
      ↓
ADK agents use the latest approved model (request_model, recommend_retraining)
```

## Folder Structure

```
backend/app/
  models/mlops.py            # ORM: MLModel, MLDataset, TrainingJob,
                             #      ModelDeployment, PredictionMetric,
                             #      PredictionFeedback, ModelExplanation
  mlops/
    __init__.py              # service exports
    constants.py             # lifecycle states, drift thresholds, windows
    schemas.py               # pydantic request/response models
    registry.py              # ModelRegistryService (states, rollback)
    datasets.py              # DatasetService (splits, versions, checksums)
    training.py              # TrainingService (pipeline, job lifecycle)
    deployments.py           # DeploymentService (stable/canary/ab routing)
    evaluation.py            # EvaluationService (quality score, compare)
    monitoring.py            # MonitoringService (PSI, drift, latency windows)
    explainability.py        # ExplainabilityService (confidence, reasoning)
    agent_tools.py           # ADK sync tools (request/evaluate/compare/recommend)
    agent.py                 # mlops_advisor LlmAgent (ADK)
    agent_query.py           # agent invocation with deterministic fallback
    api.py                   # /api/v1/mlops router
frontend/src/
  hooks/use-mlops.ts         # react-query hooks for the lifecycle APIs
  app/(dashboard)/mlops/     # Model dashboard (registry, training, drift,
                             # feedback, advisor)
  lib/constants/navigation.ts# "MLOps" nav entry
backend/alembic/versions/0007_mlops.py   # schema migration
backend/tests/unit/test_mlops_d13.py     # 44 lifecycle tests
docs/mlops/architecture.md               # this document
docs/mlops/deployment-guide.md           # deployment & cloud notes
```

## Domain Model

| Table | Purpose |
|-------|---------|
| `ml_models` | Registry entries; unique `(name, version)`; lifecycle state machine |
| `ml_datasets` | Versioned datasets (inspection images, annotated images, telemetry, maintenance history, twin snapshots) with train/validation/test splits, checksums |
| `training_jobs` | Pipeline runs: queued → running → succeeded/failed/cancelled |
| `ml_model_deployments` | Routing targets: stable (100%), canary, A-B with traffic percentages |
| `ml_prediction_metrics` | Monitoring window metrics and drift detections (ok/warning/critical) |
| `ml_prediction_feedback` | Human feedback loop (rating, correctness, comment) |
| `ml_model_explanations` | Confidence, feature importance, reasoning per prediction |

## Model Lifecycle State Machine

```
experimental ──► staging ──► production ──► deprecated ──► archived
     ▲             │  ▲          │
     └─────────────┘  └──────────┘
          (re-promote / rollback)
```

- Promotion to `production` automatically demotes the previous production
  version of the same model name to `deprecated` (single active production
  version per family).
- `rollback` re-promotes the most recent deprecated version and demotes the
  current production version.
- Deploying a staging model with `stable` strategy promotes it to production.
- Deploying with `canary`/`ab` keeps the model in `staging`; traffic is split
  deterministically (SHA-256 hash of the routing key) against the production
  baseline, so the same key always hits the same variant.

## Training Pipeline

`TrainingService.run_job` orchestrates:

1. **Data validation** — dataset exists, status `ready`, has examples, `train`
   split defined and in (0, 1].
2. **Feature engineering** — deterministic feature synthesis from dataset
   metadata, aligned with the existing `FeatureEngine` feature names.
3. **Training** — delegates to the existing `app.predict.training.trainer`
   `ModelTrainer` (lightgbm, xgboost, catboost, random_forest, hybrid).
4. **Evaluation** — metrics merged with dataset stats; stored on the job.
5. **Packaging** — artifact URI written; a new `experimental` `MLModel`
   version is registered, linked to the job and dataset.

Algorithm choice and hyperparameters are pluggable, keeping the pipeline
compatible with Vertex AI custom training as an execution backend.

## Monitoring & Drift Detection

`MonitoringService` implements:

- **Data drift** — Population Stability Index (PSI) per feature, 10 bins;
  warning ≥ 0.10, critical ≥ 0.25.
- **Prediction drift** — max class-frequency shift vs baseline;
  warning ≥ 0.05, critical ≥ 0.15.
- **Accuracy drop** — rolling accuracy vs registered baseline;
  warning ≥ 0.03, critical ≥ 0.05.
- **Latency** — rolling p95 vs baseline multiplier (1.5×/2.5×).
- **Inference errors** — rolling error rate (2%/5%).

Live inference samples are recorded in per-model rolling windows (200 samples
or 1 hour). Every check persists `PredictionMetric` rows with
ok/warning/critical status consumed by dashboards and agents.

## Explainability

`ExplainabilityService.explain` stores per-prediction records:
model version, confidence (extracted from output), feature importance
(registered per model), human-readable reasoning combining top features,
confidence, and the predicted outcome — plus input/output snapshots and
version history via the registry lineage.

## Google ADK Integration

`app/mlops/agent_tools.py` exposes sync tools (fresh DB session per call,
same pattern as the executive agent tools):

- `request_model(task_type, family)` — latest approved (production-preferred)
  model for a task type.
- `list_models(family, state)` — registry browse.
- `evaluate_predictions(model_id)` — quality summary.
- `compare_models(a, b)` — side-by-side verdict.
- `recommend_retraining(model_id)` — drift/quality/feedback-driven advice.

They are wired into the `mlops_advisor` `LlmAgent` (with the D12 security
callbacks) and invoked via `POST /api/v1/mlops/agent/query`, which falls back
to a deterministic registry summary when model credentials are absent.

## Backend APIs (`/api/v1/mlops`)

| Area | Endpoints |
|------|-----------|
| Registry | `GET/POST /models`, `GET /models/{id}`, `PATCH /models/{id}/state`, `POST /models/{id}/rollback`, `GET /models/{id}/evaluate`, `POST /models/compare` |
| Datasets | `GET/POST /datasets`, `GET /datasets/{id}`, `PATCH /datasets/{id}/status`, `POST /datasets/{id}/examples` |
| Training | `GET/POST /training/jobs`, `GET /training/jobs/{id}`, `POST .../run`, `POST .../cancel` |
| Deployments | `GET/POST /deployments`, `POST /deployments/{id}/deactivate`, `GET /deployments/resolve` |
| Monitoring | `GET /monitoring/models/{id}`, `POST /monitoring/models/{id}/check`, `POST /monitoring/inferences`, `GET /monitoring/models/{id}/history` |
| Feedback | `POST /feedback`, `GET /feedback` |
| Explainability | `POST /explain`, `GET /explanations`, `GET /explanations/{id}` |
| Agent | `POST /agent/query` |

All endpoints are protected by `ml:*` permissions (see Security).

## RBAC Matrix (new `ml:*` permissions)

| Permission | super_admin | admin | operations_manager | field_engineer | inspector | executive | auditor |
|---|---|---|---|---|---|---|---|
| `ml:model:read` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| `ml:model:write` | ✓ | ✓ | ✓ | | | | |
| `ml:model:deploy` | ✓ | ✓ | ✓ | | | | |
| `ml:dataset:read` | ✓ | ✓ | ✓ | | | ✓ | ✓ |
| `ml:dataset:write` | ✓ | ✓ | ✓ | | | | |
| `ml:training:read` | ✓ | ✓ | ✓ | | | ✓ | ✓ |
| `ml:training:run` | ✓ | ✓ | ✓ | | | | |
| `ml:eval:read` / `run` | ✓ | ✓ | ✓ | | | ✓ | ✓ |
| `ml:metrics:read` | ✓ | ✓ | ✓ | | | ✓ | ✓ |
| `ml:feedback:read` | ✓ | ✓ | ✓ | ✓ | | | |
| `ml:feedback:write` | ✓ | ✓ | ✓ | ✓ | | | |

## Frontend

`/dashboard` → **MLOps** entry opens the model lifecycle dashboard:

- **Model Registry** — table of versions with state chips, promote/rollback
  actions, canary deploy, evaluation summary, and side-by-side comparison.
- **Training** — dataset creation (typed, example counts), training job
  submission (model name, algorithm, ready dataset), run/cancel, job table.
- **Drift Monitoring** — per-model metric cards, on-demand drift check with
  findings, metric history table.
- **Feedback Loop** — ground-truth feedback records.
- **MLOps Advisor** — natural-language Q&A over registry data.

## Testing

`backend/tests/unit/test_mlops_d13.py` (44 tests):

- Registry: auto-versioning, duplicates, state machine (valid/invalid),
  production demotion, rollback semantics.
- Datasets: split validation, checksums, version increments, statuses.
- Training: dataset readiness gating, unknown algorithm rejection, successful
  pipeline → experimental registration, failure persistence, cancellation.
- Deployments: stable promotion, experimental rejection, resolution,
  deterministic canary routing, deactivation.
- Monitoring: PSI math (identical = 0, shifted > threshold), class shift,
  p95, persisted multi-metric drift reports, healthy-model `ok` reports,
  latest-status ordering.
- Evaluation/explainability: quality scores, comparison verdicts, explanation
  records (confidence, importance, reasoning).
- ADK tools: list/request/evaluate/compare/recommend against a seeded DB,
  retraining recommendations driven by drift signals.

Full suite: **1065 backend tests passing** (1021 pre-D13 + 44 new).
