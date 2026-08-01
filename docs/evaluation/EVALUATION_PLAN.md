# AI Evaluation Plan

> AeroTwin AI v1.0.0  
> Last updated: July 2026

---

## 1. Evaluation Scope

This plan defines the methodology, metrics, acceptance criteria, and procedures for evaluating all AI subsystems in AeroTwin AI. The evaluation covers seven domains aligned with Google AI Principles and production ML best practices.

### 1.1 Domains Under Evaluation

| Domain | Subsystem | Primary Metrics |
|--------|-----------|----------------|
| Computer Vision | YOLOv8-based defect detection | Precision, Recall, F1, IoU, Latency |
| Prediction Engine | Ensemble heuristics (statistical / tree / temporal) | RMSE, MAE, RUL accuracy, Calibration |
| ADK Agents | 7-agent SequentialAgent pipeline | Task Success Rate, Completion Time, Tool Accuracy |
| Digital Twin | Versioned snapshot engine | Sync Accuracy, State Integrity, Timeline Consistency |
| System Performance | API / Dashboard / WebSocket / AI workflows | Latency (avg/p95/p99), Concurrent Users |
| Responsible AI | Transparency, Fairness, Safety | Checklist compliance, Explainability Score |
| Demo Validation | Judge-facing scenarios | Acceptance criteria pass rate |

### 1.2 Evaluation Frequency

| Cadence | Trigger | Owner |
|---------|---------|-------|
| Per-commit | CI pipeline (lint, test, security) | CI/CD |
| Per-release | Before semantic version tag | QA Lead |
| Monthly | Full benchmark run + regression | ML Engineering |
| Quarterly | Responsible AI audit + fairness scan | AI Ethics Board |

---

## 2. Methodology

### 2.1 Quantitative Metrics

All quantitative metrics are collected using a standardized harness:

```python
# evaluation/harness.py (conceptual)
class EvaluationHarness:
    def __init__(self, subsystem: str):
        self.subsystem = subsystem
        self.results = []
    
    def measure(self, metric_name: str, fn: Callable, *args, **kwargs) -> float:
        start = time.perf_counter()
        try:
            output = fn(*args, **kwargs)
            latency = (time.perf_counter() - start) * 1000  # ms
            self.results.append({"metric": metric_name, "latency_ms": latency, "success": True, "output": output})
            return output
        except Exception as e:
            latency = (time.perf_counter() - start) * 1000
            self.results.append({"metric": metric_name, "latency_ms": latency, "success": False, "error": str(e)})
            raise
```

### 2.2 Qualitative Assessment

Qualitative dimensions (explainability, fairness, transparency) are assessed via:
- Structured expert review against defined rubrics
- Red-teaming for failure mode discovery
- User study simulation with defined personas

### 2.3 Statistical Rigor

| Requirement | Standard |
|-------------|----------|
| Minimum sample size | n >= 100 per metric |
| Outlier handling | IQR 3x rule (exclude beyond Q1-3*IQR / Q3+3*IQR) |
| Confidence intervals | 95% CI reported for all latency/accuracy metrics |
| Burn-in period | 10 warmup iterations discarded |

---

## 3. Computer Vision Evaluation

### 3.1 Dataset Requirements

| Requirement | Specification |
|-------------|---------------|
| Minimum test images | 500 per defect class (6,000 total) |
| Resolution range | 640x640 to 4000x4000 px |
| Lighting conditions | Daylight, dusk, overcast, low-light |
| Angle diversity | Nadir, 45-degree, side-on |
| Environmental variance | Dry, wet, foggy, dusty |

### 3.2 Metrics and Formulas

| Metric | Formula | Target |
|--------|---------|--------|
| Precision | TP / (TP + FP) | >= 0.90 |
| Recall | TP / (TP + FN) | >= 0.85 |
| F1 Score | 2 * (P * R) / (P + R) | >= 0.87 |
| mAP@0.5 | Mean AP at IoU=0.5 | >= 0.92 |
| mAP@0.5:0.95 | Mean AP across IoU thresholds | >= 0.65 |
| IoU | intersection / union | >= 0.50 (detection) |
| Inference Time | per image (CPU) | <= 500 ms |
| Inference Time | per image (GPU, T4) | <= 50 ms |
| False Positive Rate | FP / (FP + TN) | <= 0.05 |
| False Negative Rate | FN / (FN + TP) | <= 0.10 |

### 3.3 Per-Class Acceptance Criteria

| Defect Class | Min Precision | Min Recall | Notes |
|-------------|--------------|------------|-------|
| Rust | 0.85 | 0.80 | Large visual footprint |
| Corrosion | 0.88 | 0.82 | Texture-based |
| Broken Insulator | 0.95 | 0.92 | Critical safety |
| Missing Bolt | 0.90 | 0.85 | Small object challenge |
| Loose Component | 0.85 | 0.80 | Ambiguous boundary |
| Bent Structure | 0.92 | 0.88 | Geometric feature |
| Crack | 0.90 | 0.85 | Thin, high-aspect-ratio |
| Cable Damage | 0.88 | 0.82 | Fine-grained |
| Vegetation Encroachment | 0.92 | 0.90 | High contrast |
| Bird Nest | 0.90 | 0.88 | Structured texture |
| Water Leakage | 0.85 | 0.80 | Transparent challenge |
| Paint Deterioration | 0.82 | 0.78 | Subtle gradient |

### 3.4 Test Procedure

1. Load YOLOv8n model (CPU or GPU)
2. For each test image:
   a. Preprocess (CLAHE, denoise, sharpen)
   b. Run inference (conf=0.25, iou=0.45)
   c. Apply NMS
   d. Filter by confidence (reportable >= 0.60)
   e. Compute detection metrics against ground truth
3. Aggregate per-class and overall metrics
4. Report mean + 95% CI

---

## 4. Prediction Engine Evaluation

### 4.1 Prediction Accuracy

| Metric | Formula | Target |
|--------|---------|--------|
| RMSE | sqrt(mean((y_true - y_pred)^2)) | <= 15.0 |
| MAE | mean(abs(y_true - y_pred)) | <= 10.0 |
| MAPE | mean(abs((y_true - y_pred) / y_true)) * 100 | <= 20% |
| R² | 1 - (SS_res / SS_tot) | >= 0.75 |
| RUL Accuracy (7-day) | abs(predicted - actual) <= 7 days | >= 90% |
| RUL Accuracy (30-day) | abs(predicted - actual) <= 30 days | >= 85% |
| RUL Accuracy (90-day) | abs(predicted - actual) <= 90 days | >= 80% |
| Failure Prediction Precision | TP / (TP + FP) | >= 0.80 |
| Failure Prediction Recall | TP / (TP + FN) | >= 0.75 |

### 4.2 Confidence Calibration

| Test | Method | Target |
|------|--------|--------|
| Calibration curve | Predicted vs observed failure rate | Slope 0.9-1.1 |
| Brier Score | mean((p_i - y_i)^2) | <= 0.15 |
| ECE (Expected Calibration Error) | mean(|acc - conf|) over bins | <= 0.10 |
| MCE (Maximum Calibration Error) | max(|acc - conf|) over bins | <= 0.20 |

### 4.3 Explainability Quality

| Dimension | Assessment Method | Target |
|-----------|-------------------|--------|
| Feature Attribution | SHAP/permutation importance stability | Top 5 features >= 80% repeatable |
| Reason Code Coverage | % of predictions with >= 1 contrib. factor | >= 95% |
| Explanation Completeness | Expert review: factors explain outcome | >= 4.0 / 5.0 |

### 4.4 Test Procedure

1. Generate test dataset of 1,000 synthetic tower profiles spanning healthy to critical
2. For each profile:
   a. Extract 30 features via FeatureEngine
   b. Run all 10 predictors (statistical, LightGBM, XGBoost, CatBoost, RF, TimeSeries, LSTM, Transformer, Hybrid)
   c. Record failure_probability, rul_days, confidence_score, contributing_factors
3. Compare against ground-truth labels derived from simulation
4. Report ensemble metrics (weighted by ENSEMBLE_WEIGHTS)

---

## 5. Google ADK Agents Evaluation

### 5.1 Task-Level Metrics

| Metric | Definition | Target |
|--------|-----------|--------|
| Task Success Rate | % of workflows completing all 7 agent steps | >= 90% |
| Average Completion Time | wall-clock time from start to final output | <= 120s |
| Tool Usage Accuracy | % of tool calls with correct parameters | >= 95% |
| Planning Quality | Expert review of mission_plan completeness | >= 4.0 / 5.0 |
| Recovery from Failures | % of retried steps that succeed | >= 80% |
| Agent Collaboration Success | % of inter-agent data handoffs without error | >= 95% |

### 5.2 Per-Agent Metrics

| Agent | Key Metric | Target |
|-------|-----------|--------|
| Weather Intelligence | Weather data retrieval success | >= 98% |
| Mission Planner | Flight safety assessment accuracy | >= 95% |
| Vision Inspector | Image analysis completion rate | >= 90% |
| Digital Twin Agent | Twin state sync success | >= 95% |
| Predictive Maintenance | Prediction persistence success | >= 95% |
| Safety Compliance | Compliance violation detection | >= 90% |
| Executive Reporting | Report generation success | >= 95% |

### 5.3 Test Procedure

1. Define 50 test scenarios covering normal operations, edge cases, and failure conditions
2. For each scenario:
   a. Create InspectionRequest with tower_id, image_gcs_paths, priority
   b. Execute via Runner.run_async()
   c. Record each agent's start/end time, tool calls, errors, retries
3. Aggregate per-agent and overall metrics
4. Validate state machine transitions against WorkflowStatus enum

---

## 6. Digital Twin Evaluation

### 6.1 Validation Metrics

| Metric | Definition | Target |
|--------|-----------|--------|
| Synchronization Accuracy | Health score difference: pipeline vs direct calc | <= 2.0 points |
| Timeline Consistency | All events chronologically ordered with valid types | 100% |
| State Integrity | Version monotonic, no gaps, UNIQUE constraint | 100% |
| Historical Accuracy | Replay: same inputs produce same outputs | 100% |
| Risk-Health Correlation | Pearson r between health and risk scores | >= 0.70 |
| Trend Detection Accuracy | Direction matches actual health trajectory | >= 90% |

### 6.2 Test Procedure

1. Create 200 synthetic tower states spanning health 0-100
2. For each state:
   a. Run SyncPipeline with known inputs
   b. Verify health score matches direct HealthScoreCalculator call
   c. Verify risk score matches direct RiskCalculator call
   d. Verify timeline events recorded with correct types
   e. Verify version increments monotonically
3. Test consistency: same inputs produce identical SyncResult
4. Test replay: replay inspection history produces same final state

---

## 7. System Performance Benchmarks

### 7.1 Latency SLOs

| Endpoint / Operation | Avg Target (ms) | P95 Target (ms) | P99 Target (ms) |
|---------------------|-----------------|-----------------|-----------------|
| Health Check | 5 | 20 | 50 |
| List Towers | 50 | 150 | 300 |
| Get Tower | 30 | 100 | 200 |
| Create Inspection | 100 | 300 | 500 |
| Vision Detect | 500 | 1000 | 2000 |
| Vision Batch (10 imgs) | 3000 | 5000 | 8000 |
| Predict Health | 100 | 300 | 500 |
| Predict RUL | 80 | 250 | 400 |
| Predict Failure | 90 | 275 | 450 |
| Digital Twin Get | 50 | 150 | 300 |
| Digital Twin Sync | 150 | 400 | 750 |
| Agent Workflow (full) | 60000 | 120000 | 180000 |
| Agent Workflow (single) | 15000 | 30000 | 45000 |
| Dashboard Load | 2000 | 5000 | 8000 |
| WebSocket (P95 frame) | 50 | 150 | 300 |

### 7.2 Concurrent User Targets

| Scenario | Target | Measurement Method |
|----------|--------|-------------------|
| Normal load | 250 concurrent users | Locust steady-state 5min |
| Peak load | 1,000 concurrent users | Locust ramp-up 10min |
| Stress test | 2,500 concurrent users | Locust spike 2min |
| Endurance | 500 users for 2 hours | Locust sustained load |
| Burst | 100 simultaneous AI workflows | Celery worker saturation |

### 7.3 Resource Utilization Targets

| Resource | Target | Measurement |
|----------|--------|------------|
| API CPU | <= 70% under 250 users | Prometheus |
| API Memory | <= 2 GB under 250 users | Prometheus |
| Worker CPU | <= 75% under 100 workflows | Prometheus |
| Worker Memory | <= 4 GB under 100 workflows | Prometheus |
| DB Connections | <= 80% of max_connections | Postgres exporter |
| Redis Memory | <= 60% of maxmemory | Redis exporter |

---

## 8. Responsible AI Evaluation

### 8.1 Transparency

| Requirement | Verification | Status |
|------------|-------------|--------|
| Model cards for all AI components | Review docs/architecture/ | Target |
| Confidence scores exposed in API responses | Check api-reference.md | Pass |
| Confidence thresholds documented | Check config.py defaults | Pass |
| Known limitations documented | Create KNOWN_LIMITATIONS.md | Target |

### 8.2 Fairness

| Dimension | Assessment | Target |
|-----------|-----------|--------|
| Geographic bias | Test across all 8 regions in dataset | Defect detection variance < 5% |
| Tower type bias | Test across guyed, monopole, lattice | RUL accuracy variance < 10% |
| Weather condition bias | Test across all weather factors | Detection accuracy variance < 5% |

### 8.3 Safety

| Mechanism | Verification | Status |
|-----------|-------------|--------|
| Human-in-the-loop approval gates | ApprovalPlugin | Pass |
| Confidence threshold for reportable defects | >= 0.60 | Pass |
| Critical defect manual review flag | requires_manual_review | Pass |
| Circuit breaker for cascading failures | CircuitBreaker in reliability | Pass |
| Graceful degradation on service failure | Fallback strategies in agents | Pass |
| Input validation on all API endpoints | Pydantic schemas | Pass |
| Rate limiting | RateLimiter middleware | Pass |

---

## 9. Demo Validation

### 9.1 Judge Test Scenarios

| Scenario ID | Description | Expected Outcome | Acceptance Criteria |
|------------|-------------|-----------------|-------------------|
| DS-01 | Upload tower image for inspection | InspectionReport with >= 1 defect | Response time < 5s, confidence >= 0.60 |
| DS-02 | Get health score for healthy tower | HealthSnapshot score > 85 | HealthScoreCalculator returns > 85 |
| DS-03 | Predict RUL for damaged asset | RUL < 30 days, wear_level = "severe" | RULEstimator matches defect severity |
| DS-04 | Full agent workflow for tower A-127 | 7 agents complete sequentially | All output_keys populated, no errors |
| DS-05 | Digital twin sync after inspection | Version increments, timeline updated | SyncResult.status == "completed" |
| DS-06 | What-if storm simulation | Health drops, risk increases | Health change < -5, risk change > +10 |
| DS-07 | Dashboard loads with 8 KPI cards | All data rendered | DOM contains all 8 KPI titles |
| DS-08 | Concurrent 10 inspection requests | All complete with valid results | 100% success rate, no failures |
| DS-09 | Explain prediction for critical defect | >= 3 contributing factors | Explanation contains actionable reasons |
| DS-10 | Enterprise agent collaboration | Executive report summarizes all findings | Report contains health, risk, predictions |

### 9.2 Acceptance Criteria for Judge Demo

| Category | Criteria | Pass Threshold |
|----------|----------|---------------|
| Correctness | All AI outputs are factually consistent with inputs | 100% of test cases |
| Responsiveness | API responses within SLO | >= 95% of requests |
| Reliability | No unhandled exceptions during demo | 0 errors |
| Explainability | Every prediction has at least one reason | >= 90% of predictions |
| Visual Quality | Dashboard renders without console errors | Clean console |
| Security | No sensitive data in responses | Zero findings |

---

## 10. Evaluation Infrastructure

### 10.1 Required Tooling

| Tool | Purpose | Configuration |
|------|---------|---------------|
| pytest + pytest-benchmark | Unit/integration/benchmark tests | `pyproject.toml` |
| Locust | Load testing | `tests/load/locustfile.py` |
| Prometheus + Grafana | Production monitoring | `infrastructure/prometheus/`, `infrastructure/grafana/` |
| OpenTelemetry | Distributed tracing | `infrastructure/otel/otel-collector.yml` |
| Sentry | Error tracking | `pyproject.toml` deps |

### 10.2 Evaluation Environments

| Environment | Hardware | Purpose |
|-------------|----------|---------|
| CI (GitHub Actions) | 4 vCPU, 16 GB | Per-commit lint/test/security |
| Staging | Cloud Run 2 vCPU, 4 GB | Pre-release full benchmark |
| Production | Cloud Run 2-20 vCPU, HPA | Live monitoring |
| Local Dev | Dev machine | Unit evaluation, debugging |

---

## 11. Reporting Cadence

| Report | Frequency | Audience | Format |
|--------|-----------|----------|--------|
| CI Test Report | Per-commit | Engineering | GitHub Actions summary |
| Benchmark Report | Pre-release | Engineering + QA | Markdown + HTML |
| Metrics Dashboard | Real-time | Operations | Grafana |
| AI Quality Report | Per-release | All stakeholders | Markdown + PDF |
| Responsible AI Audit | Quarterly | AI Ethics Board | Structured document |
| Production SLO Report | Weekly | SRE + ML | Grafana snapshot + report |

---

## 12. Sign-Off Criteria

| Criterion | Minimum Threshold | Gate |
|-----------|------------------|------|
| Unit test pass rate | 100% | CI |
| Integration test pass rate | 100% | CI |
| Performance benchmark SLOs | >= 95% within target | Pre-release |
| Load test (1000 users) | Error rate < 1%, P95 within 2x SLO | Pre-release |
| Code coverage | >= 80% lines | CI |
| Responsible AI checklist | All items addressed | Pre-release |
| Judge validation | All 10 scenarios pass | Pre-release |
| Security scan | Zero critical/high findings | CI |

---

*This evaluation plan is reviewed and updated each release cycle.*
