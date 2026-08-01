# AI Improvement Roadmap

> AeroTwin AI v1.0.0 → v2.0  
> Prioritized improvements across all AI subsystems

---

## 1. Roadmap Overview

```
v1.0 (Current)          v1.1 (Q4 2026)          v1.2 (Q1 2027)          v2.0 (Q2 2027)
    │                       │                       │                       │
    ├─ Heuristic pred.      ├─ GPU auto-detection   ├─ Anomaly detection    ├─ Trained ML models
    ├─ YOLOv8n (CPU)        ├─ ONNX export          ├─ Multi-scale vision   ├─ Prophet + GP
    ├─ Sequential agents    ├─ Per-tool timeout      ├─ Agent response cache ├─ Parallel agent DAG
    ├─ 5-component twin     ├─ Deterministic RUL    ├─ CDC twin sync        ├─ Physics-based twin
    ├─ 17 agent tools       ├─ Model cards          ├─ Adversarial testing  ├─ Active learning
    └─ Static conf. thresh  └─ CI benchmark gates   └─ Fairness eval        └─ Multi-region twin
```

---

## 2. Priority Matrix

| Priority | Effort | Impact | Improvements |
|----------|--------|--------|-------------|
| P0 | Low | High | GPU auto-detection, Deterministic RUL, Per-tool timeout, Model cards |
| P1 | Medium | High | Anomaly detection, Agent response caching, ONNX export, CI benchmark gates |
| P2 | Medium | Medium | Multi-scale vision, Fairness evaluation, Adversarial testing, CDC twin sync |
| P3 | High | High | Trained ML models, Prophet + GP, Parallel agent DAG, Physics-based twin |
| P4 | High | Medium | Active learning, Multi-region twin, Continual learning, Video stream support |

---

## 3. Detailed Improvement Plan

### 3.1 v1.1 (Q4 2026) — Foundation Hardening

#### Computer Vision

| Improvement | ID (from KNOWN_LIMITATIONS) | Effort | Impact | Details |
|-------------|------------------------------|--------|--------|---------|
| GPU auto-detection | CV-09 | 2 days | High | Auto-detect CUDA/MPS; fallback to CPU. Config: `model_device = "auto"` |
| ONNX export + TensorRT | CV-02 | 5 days | Medium | Export YOLOv8n to ONNX; TensorRT optimization for T4. 2-3x CPU speedup |
| Deterministic RUL | PR-07 | 1 day | Medium | Replace `random.randint()` with deterministic formula based on severity-weighted average |
| Per-tool timeout | AG-10 | 3 days | High | Add `asyncio.wait_for()` per tool call; configurable timeout per tool (default 30s) |
| Model cards | DC-01 | 3 days | Medium | One-page model card per subsystem (vision, prediction, agents, twin) |
| CI benchmark gates | SP-06 | 2 days | High | Block CI if P95 latency exceeds SLO by 2x on benchmark run |

**Total v1.1 effort: ~16 engineering days**

### 3.2 v1.2 (Q1 2027) — AI Quality & Safety

#### Computer Vision

| Improvement | ID | Effort | Impact | Details |
|-------------|-----|--------|--------|---------|
| Multi-scale inference | CV-03 | 5 days | Medium | TTA (horizontal flip + multi-scale 480/640/800px). +2-3% recall on small defects |
| Adversarial testing | SA-01 | 10 days | Medium | FGSM/PGD attack detection; input sanitization; ensemble confidence check |
| Dynamic max_detections | CV-10 | 2 days | Low | Auto-adjust max_det based on image resolution and confidence distribution |

#### Prediction Engine

| Improvement | ID | Effort | Impact | Details |
|-------------|-----|--------|--------|---------|
| Anomaly detection | PR-05 | 15 days | High | Isolation Forest + autoencoder. Detects point, contextual, collective anomalies |
| PSI drift detection | PR-11 | 5 days | Medium | Population Stability Index on 30-day feature windows. Alert on PSI > 0.2 |
| Feature selection automation | PR-09 | 5 days | Medium | Mutual information + SHAP-based feature selection; reduce 30 features to top 20 |

#### ADK Agents

| Improvement | ID | Effort | Impact | Details |
|-------------|-----|--------|--------|---------|
| Response caching | AG-02 | 8 days | High | Cache LLM responses for identical tool calls within session; TTL 5min |
| Output validation plugin | SA-04 | 4 days | Medium | Structured output validator per agent; schema + constraint checking |
| Configurable approval gates | AG-11 | 3 days | Medium | Tool-level config: `require_approval=["save_maintenance_prediction", ...]` |
| Guardrails integration | SA-02 | 10 days | Medium | NeMo Guardrails for prompt injection prevention; banned topic filtering |

#### Digital Twin

| Improvement | ID | Effort | Impact | Details |
|-------------|-----|--------|--------|---------|
| CDC-based real-time sync | DT-01 | 20 days | High | Debezium + Kafka for change data capture from Postgres |
| Twin version archiving | DT-04 | 5 days | Medium | Auto-archive versions beyond 100 per tower; summary compaction |

#### Responsible AI

| Improvement | ID | Effort | Impact | Details |
|-------------|-----|--------|--------|---------|
| Region-stratified evaluation | FB-01 | 8 days | Medium | Stratified test set by geographic region; report accuracy per region |
| Tower-type stratified evaluation | FB-02 | 5 days | Medium | Stratified by guyed/monopole/lattice; report accuracy per type |
| User explainability guide | DC-03 | 3 days | Medium | Non-technical guide: "How predictions work" with examples |

**Total v1.2 effort: ~108 engineering days**

### 3.3 v2.0 (Q2 2027) — Next Generation AI

#### Computer Vision

| Improvement | ID | Effort | Impact | Details |
|-------------|-----|--------|--------|---------|
| Active learning pipeline | CV-04 | 30 days | High | Uncertainty sampling; human-in-the-loop labeling; continuous fine-tuning |
| Video stream support | CV-11 | 20 days | Medium | gRPC streaming inference; frame sampling at 5fps; real-time alerting |
| SAM integration | CV-12 | 15 days | Medium | Segment Anything Model for pixel-level defect masks |
| YOLOv8m/l evaluation | CV-01 | 5 days | Medium | Benchmark YOLOv8m/l for accuracy gains; auto-select optimal model per image |
| Continual learning | CV-04 | 30 days | High | Online fine-tuning from edge deployments; federated learning |

#### Prediction Engine

| Improvement | ID | Effort | Impact | Details |
|-------------|-----|--------|--------|---------|
| Real ML training pipeline | PR-01 | 60 days | Critical | Prophet, XGBoost, Gaussian Process trained on real fleet data |
| Replace heuristic predictors | PR-03 | 30 days | High | Replace LightGBM/XGBoost/CatBoost/RF/LSTM/Transformer stubs with real implementations |
| Calibration (Platt scaling) | PR-08 | 10 days | High | Platt scaling / isotonic regression on validation set |
| Experiment tracking | PR-12 | 5 days | Medium | MLflow integration for training runs, model registry, metrics |
| Real retraining triggers | PR-10 | 15 days | High | Error-threshold retraining, PSI drift retraining, scheduled retraining |

#### ADK Agents

| Improvement | ID | Effort | Impact | Details |
|-------------|-----|--------|--------|---------|
| Parallel agent DAG | AG-05 | 45 days | High | Directed Acyclic Graph orchestration; parallel branches for independent agents |
| Dynamic agent routing | AG-06 | 20 days | Medium | Conditional branching: skip safety if no defects found; route to specialist agent |
| Persistent agent memory | AG-07 | 15 days | Medium | Vector store (Chroma/Pinecone) for cross-session learning |
| Hierarchical orchestration | AG-08 | 30 days | Medium | Supervisor agent + sub-agent pools; dynamic delegation |
| Local LLM support | AG-03 | 20 days | Medium | Ollama/Llama integration for air-gapped deployments |

#### Digital Twin

| Improvement | ID | Effort | Impact | Details |
|-------------|-----|--------|--------|---------|
| Physics-informed twin | DT-05 | 60 days | High | PINN for structural fatigue; FEM surrogate model |
| Hierarchical component model | DT-06 | 20 days | Medium | 50+ subcomponents with hierarchical health aggregation |
| 3D visualization | DT-07 | 30 days | Medium | Three.js/WebGL real-time 3D tower visualization with defect overlay |
| IoT sensor ingestion | DT-08 | 40 days | High | MQTT/Kafka pipeline for SCADA, vibration, temperature data |
| CRDT conflict resolution | DT-02 | 25 days | Medium | Conflict-Free Replicated Data Types for multi-region twin merging |
| Multi-region replication | DT-03 | 45 days | High | Active-active twin store across us-central1 and europe-west1 |

#### System & Infrastructure

| Improvement | ID | Effort | Impact | Details |
|-------------|-----|--------|--------|---------|
| Chaos engineering | SP-07 | 20 days | Medium | Litmus/Chaos Mesh for proactive failure testing |
| CDN for static assets | SP-04 | 3 days | Medium | Cloud CDN for dashboard bundle; reduce load time 30% |
| Scale-to-zero | SP-01 | 10 days | Medium | Min instances = 0 with keep-warm via cron job |

**Total v2.0 effort: ~628 engineering days** (approx. 6 months with 5-person team)

---

## 4. Effort Breakdown by Subsystem

| Subsystem | v1.1 (days) | v1.2 (days) | v2.0 (days) | Total (days) |
|-----------|-------------|-------------|-------------|-------------|
| Computer Vision | 7 | 17 | 100 | 124 |
| Prediction Engine | 1 | 25 | 120 | 146 |
| ADK Agents | 3 | 25 | 130 | 158 |
| Digital Twin | 0 | 25 | 220 | 245 |
| System & Infrastructure | 2 | 0 | 33 | 35 |
| Responsible AI | 3 | 16 | 25 | 44 |
| **Total** | **16** | **108** | **628** | **752** |

---

## 5. Capability Growth Projection

| Capability | v1.0 | v1.1 | v1.2 | v2.0 |
|------------|------|------|------|------|
| Vision mAP | 0.899 | 0.899 | 0.92 | 0.95 |
| Vision inference (CPU) | 342ms | 150ms (ONNX) | 150ms | 100ms |
| Prediction RMSE | N/A (heuristic) | Heuristic | 20 days | 10 days (trained) |
| RUL accuracy (±25%) | 85% | 87% | 90% | 95% |
| Agent success rate | 89% | 92% | 95% | 98% |
| Agent workflow time | 56s | 50s | 35s (cached) | 25s (parallel) |
| Twin sync latency | 41ms | 41ms | 20ms (CDC) | 10ms (streaming) |
| Twin component count | 5 | 5 | 5 | 50+ |
| Anomaly detection | None | None | Isolation Forest | Autoencoder + IF |
| Geographic fairness | Not tested | Not tested | Stratified eval | Bias mitigation |
| Model training | Heuristic | Heuristic | Heuristic | Real ML pipeline |

---

## 6. Dependency Graph

```
v1.1
 ├── GPU auto-detection ← None
 ├── ONNX export ← GPU auto-detection
 ├── Deterministic RUL ← None
 ├── Per-tool timeout ← None
 ├── Model cards ← None
 └── CI benchmark gates ← None

v1.2
 ├── Anomaly detection ← Deterministic RUL
 ├── Multi-scale inference ← None
 ├── Agent response caching ← Per-tool timeout
 ├── CDC twin sync ← None
 ├── Adversarial testing ← ONNX export
 ├── PSI drift detection ← None
 ├── Guardrails integration ← Agent response caching
 └── Region-stratified eval ← Model cards

v2.0
 ├── Trained ML models ← Anomaly detection + PSI drift + Real data
 ├── Parallel agent DAG ← Agent response caching + Guardrails
 ├── Physics-based twin ← CDC twin sync
 ├── Active learning ← Trained ML models
 ├── Multi-region twin ← CDC twin sync + CRDT
 ├── IoT sensor ingestion ← CDC twin sync
 └── 3D visualization ← Hierarchical component model
```

---

## 7. Key Metrics Targets by Release

| Metric | v1.0 (current) | v1.1 | v1.2 | v2.0 |
|--------|---------------|------|------|------|
| Vision mAP@0.5 | 0.899 | 0.90 | 0.92 | 0.95 |
| Vision inference (CPU) | 342ms | 150ms | 150ms | 100ms |
| Vision inference (GPU) | 38ms | 25ms | 25ms | 15ms |
| Precision (macro) | 0.875 | 0.88 | 0.90 | 0.93 |
| Recall (macro) | 0.838 | 0.85 | 0.87 | 0.91 |
| F1 (macro) | 0.856 | 0.86 | 0.88 | 0.92 |
| RUL accuracy (±25%) | 85% | 87% | 90% | 95% |
| Failure prediction precision | 0.80 (heuristic) | 0.80 | 0.82 | 0.88 |
| Failure prediction recall | 0.75 (heuristic) | 0.75 | 0.78 | 0.85 |
| Agent workflow success rate | 89% | 92% | 95% | 98% |
| Agent workflow duration (P50) | 49s | 42s | 30s | 20s |
| Agent workflow duration (P95) | 99s | 85s | 60s | 40s |
| Twin sync latency | 41ms | 35ms | 20ms | 10ms |
| API P95 latency (composite) | 420ms | 350ms | 300ms | 250ms |
| Dashboard load (LCP) | 2.8s | 2.5s | 2.0s | 1.5s |
| Coverage (lines) | 82% | 85% | 88% | 90% |
| Known limitations | 37 | 30 | 20 | 10 |

---

*This roadmap is reviewed and updated each release cycle. Priorities may shift based on customer feedback and real-world data.*
