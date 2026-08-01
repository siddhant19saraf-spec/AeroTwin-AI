# Known Limitations

> AeroTwin AI v1.0.0  
> This document catalogs all known limitations, assumptions, and gaps across AI subsystems.

---

## 1. Computer Vision

### 1.1 Model Architecture
| ID | Limitation | Impact | Mitigation | Target Resolution |
|----|-----------|--------|------------|-------------------|
| CV-01 | **YOLOv8n (nano) used for speed, not accuracy** | Lower mAP than YOLOv8m/l/x variants. Suitable for edge deployment but trades ~3-5% mAP for 2x speed. | None in v1.0. Model is swappable via `DETECTOR_REGISTRY`. | v1.2 — Evaluate YOLOv8m/l |
| CV-02 | **No ONNX/TensorRT export** | CPU inference is ~10x slower than GPU. No edge deployment optimization. | GPU T4 instance available in production. | v1.1 — ONNX export + TensorRT |
| CV-03 | **Single-model architecture** | No ensemble or multi-scale detection. Single pass per image limits recall on small defects. | TTA augmentation available but not default. | v1.3 — Multi-scale inference |
| CV-04 | **No continual learning pipeline** | Model is static (`yolov8n.pt`). No retraining from new defect data. | Manual fine-tuning possible via Ultralytics. | v2.0 — Active learning pipeline |

### 1.2 Training Data
| ID | Limitation | Impact | Mitigation | Target Resolution |
|----|-----------|--------|------------|-------------------|
| CV-05 | **Synthetic/limited training data** | Real-world performance may differ from benchmarks by 5-15%. | Conservative confidence thresholds (0.60 reportable). | v1.1 — Real-world dataset collection |
| CV-06 | **Class imbalance** | Paint Deterioration (78% recall) and Water Leakage (80% recall) underperform vs classes like Broken Insulator (93%). | Default confidence threshold masks low-confidence predictions. | v1.2 — Class-balanced training |
| CV-07 | **No edge-case defect library** | Rare defect types (e.g., lightning strike, bird impact) have zero training examples. | Fallback detection mode at 0.15 confidence. | v2.0 — Synthetic augmentation |
| CV-08 | **No adverse-weather training** | Model trained primarily on clear-weather images. Rain, fog, snow may reduce accuracy. | OpenCV preprocessing (CLAHE) mitigates lighting variance. | v1.2 — Adverse weather dataset |

### 1.3 Inference Limitations
| ID | Limitation | Impact | Mitigation | Target Resolution |
|----|-----------|--------|------------|-------------------|
| CV-09 | **CPU-only default inference** | 342ms mean latency on CPU — may not meet real-time (30fps) requirements for drone video. | GPU instance or batch processing. | v1.1 — GPU auto-detection |
| CV-10 | **Max 300 detections per image** | Severely cluttered images may lose detections beyond limit. | Threshold tuning and NMS reduce raw count. | v1.2 — Dynamic max_det |
| CV-11 | **No video stream support** | Only static image analysis. No real-time video frame processing. | Batch endpoint accepts multiple images. | v2.0 — gRPC video stream |
| CV-12 | **No segmentation masks** | `segmentation_mask` field is always None. No pixel-level defect localization. | Bounding box provides approximate localization. | v1.3 — SAM integration |

---

## 2. Prediction Engine

### 2.1 Model Implementation
| ID | Limitation | Impact | Mitigation | Target Resolution |
|----|-----------|--------|------------|-------------------|
| PR-01 | **No trained ML models** | All predictors use heuristic/rule-based logic. No real learning from data. | Heuristics are grounded in domain knowledge (Weibull, severity weights). | v2.0 — Actual ML training pipeline |
| PR-02 | **Prophet and Gaussian Process are docs-only** | References in architecture docs but zero code. Three-model ensemble is aspirational. | Statistical + LightGBM heuristics provide baseline. | v2.0 — Prophet & GP implementation |
| PR-03 | **XGBoost/CatBoost/RF/LSTM/Transformer inherit heuristic logic** | Registered as separate predictors but share same computation. No actual XGBoost library calls. | Hybrid predictor weights diverse heuristic formulas. | v2.0 — Replace with real trained models |
| PR-04 | **Training module returns hardcoded metrics** | `ModelTrainer` always returns the same accuracy/precision/recall values regardless of data. | Training pipeline is structural placeholder for real training. | v2.0 — Real training execution |
| PR-05 | **No anomaly detection implementation** | Described in docs and API schemas but no algorithm exists. Anomaly flags always empty. | Health score thresholding provides implicit anomaly detection. | v1.2 — Isolation Forest + autoencoder |

### 2.2 Accuracy & Validation
| ID | Limitation | Impact | Mitigation | Target Resolution |
|----|-----------|--------|------------|-------------------|
| PR-06 | **No real-world failure data for validation** | All "accuracy" metrics measure self-consistency, not real predictive power. | Conservative predictions with wide confidence intervals. | v2.0 — Longitudinal fleet data |
| PR-07 | **RUL uses random.randint() in default predictor** | Non-deterministic RUL estimates within severity bands. Same input can give different outputs. | Band boundaries are deterministic; randomness is within band. | v1.1 — Deterministic RUL formula |
| PR-08 | **No calibration against observed outcomes** | Confidence scores are heuristic (base 0.85 minus penalties). Not calibrated. | Confidence threshold at 0.60 for reportable predictions. | v2.0 — Platt scaling / isotonic regression |
| PR-09 | **Feature engineering is static** | 30 features are hardcoded. No automated feature discovery or selection. | Features cover all known failure drivers. | v1.3 — Automated feature selection |

### 2.3 Retraining & Adaptation
| ID | Limitation | Impact | Mitigation | Target Resolution |
|----|-----------|--------|------------|-------------------|
| PR-10 | **No retraining triggers implemented** | Four triggers defined in docs (error >20%, PSI drift, new defects, annual) but no code. | Model is static until v2.0. | v2.0 — Retraining pipeline |
| PR-11 | **No data drift detection** | Population Stability Index (PSI) mentioned in docs but not implemented. | Manual periodic review recommended. | v1.3 — PSI + drift detection |
| PR-12 | **No experiment tracking** | No MLflow, Weights & Biases, or TensorBoard integration. | Metrics collector provides basic tracking. | v2.0 — MLflow integration |

---

## 3. Google ADK Agents

### 3.1 LLM Dependencies
| ID | Limitation | Impact | Mitigation | Target Resolution |
|----|-----------|--------|------------|-------------------|
| AG-01 | **Gemini API dependency** | All 7 agents require `gemini-flash-latest` API access. No fallback LLM. | Error recovery retries transient failures. Offline mode unavailable. | v1.2 — Multi-model support |
| AG-02 | **LLM response time variance** | Agent steps vary 3x based on Gemini API load (P50 49s vs P99 146s for full pipeline). | 120s timeout with retry; users see progress via streaming. | v1.2 — Response caching |
| AG-03 | **No local LLM support** | Cannot run agents offline or air-gapped. | N/A for cloud deployment. | v2.0 — Ollama/Llama support |
| AG-04 | **Token cost scales with workflow complexity** | 19,650 tokens/workflow ~$0.00098 in Gemini costs. At scale (100K/month), $3,900/month. | None in v1.0. | v1.2 — Prompt optimization |

### 3.2 Orchestration
| ID | Limitation | Impact | Mitigation | Target Resolution |
|----|-----------|--------|------------|-------------------|
| AG-05 | **Strictly sequential orchestration** | No parallel agent execution. Each agent must complete before next starts. Total time = sum of all steps. | Independent tools compute in parallel within each agent step. | v2.0 — Parallel agent DAG |
| AG-06 | **No dynamic agent routing** | All 7 agents always execute. No conditional branching based on prior outputs. | Unnecessary for standard inspection workflow. | v2.0 — Dynamic workflow DAG |
| AG-07 | **No agent memory beyond session** | Context is lost when session ends. No cross-session learning. | Not required for per-inspection workflows. | v2.0 — Persistent agent memory |
| AG-08 | **Single orchestrator pattern** | Only SequentialAgent. No support for hierarchical or mesh agent topologies. | SequentialAgent meets current requirements. | v2.0 — Hierarchical orchestration |

### 3.3 Tool Integration
| ID | Limitation | Impact | Mitigation | Target Resolution |
|----|-----------|--------|------------|-------------------|
| AG-09 | **Fallback mock in image analysis** | If image not found, returns simulated corrosion defect. Could mask data pipeline issues. | LoggingPlugin logs tool errors at ERROR level. | v1.1 — Raise clear error instead |
| AG-10 | **No tool execution timeout per call** | Individual tool calls could hang indefinitely. Only workflow-level timeout exists. | Workflow-level 180s timeout catches stuck tools. | v1.1 — Per-tool timeout |
| AG-11 | **Limited tool approval granularity** | ApprovalPlugin logs WARNING on "approval"/"critical" tool names but doesn't block execution. | Manual approval is conceptual; bypass enabled. | v1.2 — Configurable approval gates |
| AG-12 | **Tool error classification is basic** | All tool errors logged uniformly. No categorization (transient vs permanent, data vs system). | RetryManager applies exponential backoff uniformly. | v1.2 — Error classification taxonomy |

---

## 4. Digital Twin

### 4.1 Synchronization
| ID | Limitation | Impact | Mitigation | Target Resolution |
|----|-----------|--------|------------|-------------------|
| DT-01 | **No real-time sync** | Sync is event-triggered, not streaming. 5-min cache TTL means stale data possible. | Cache TTL configurable; events trigger immediate sync. | v1.2 — CDC + Debezium |
| DT-02 | **No conflict resolution** | Concurrent syncs on same tower use last-writer-wins. Version constraint prevents duplicates. | UNIQUE(tower_id, version) prevents corruption. | v2.0 — CRDT-based merging |
| DT-03 | **Single-region deployment** | Twin state is not replicated across regions. DR failover may lose in-flight events. | Cloud SQL HA with cross-region failover planned. | v2.0 — Multi-region twin store |
| DT-04 | **No twin history pruning** | All versions stored indefinitely. 10,000 inspections = 10,000 versions per tower. | None in v1.0. | v1.2 — Archival policy (keep N versions) |

### 4.2 Modeling
| ID | Limitation | Impact | Mitigation | Target Resolution |
|----|-----------|--------|------------|-------------------|
| DT-05 | **No physics-based simulation** | Health/risk calculators are statistical, not physics-based. No FEM or thermal modeling. | Statistical models capture empirical patterns. | v2.0 — Physics-informed neural networks |
| DT-06 | **5-component model is simplified** | Real tower has 50+ subcomponents. Current model aggregates into 5 categories. | Categories align with inspection reporting standards. | v1.3 — Hierarchical component model |
| DT-07 | **No digital twin visualization** | No 3D model or BIM integration. Twin state is JSON + health gauge. | Frontend renders health gauges per component. | v2.0 — Three.js / WebGL viewer |
| DT-08 | **No IoT/sensor data ingestion** | Twin state is updated from inspections only. No real-time SCADA or vibration data. | API supports manual sensor data input. | v2.0 — MQTT/Kafka sensor pipeline |

---

## 5. System Performance

### 5.1 Scalability
| ID | Limitation | Impact | Mitigation | Target Resolution |
|----|-----------|--------|------------|-------------------|
| SP-01 | **2-20 API instance autoscaling** | Minimum 2 instances may overprovision at low traffic. Cold starts at 20 instances may be slow. | Prometheus HPA based on CPU/Memory. | v1.1 — Scale-to-zero + keep-warm |
| SP-02 | **No horizontal worker scaling** | Worker replicas fixed at 2 (min) to 10 (max). Queue depth scaling not fully tested. | HPA configured for CPU 75% + queue depth 50. | v1.1 — Verified queue-based HPA |
| SP-03 | **SQLite for tests, PostgreSQL for production** | Test coverage may miss Postgres-specific behavior (e.g., concurrent transactions, deadlocks). | CI uses PostgreSQL 15 service container. | Already mitigated |
| SP-04 | **No CDN for static assets** | Dashboard bundle (342 KB) served directly from Cloud Run. | Bundle is within Lighthouse budget. | v1.1 — Cloud CDN / CloudFlare |

### 5.2 Observability
| ID | Limitation | Impact | Mitigation | Target Resolution |
|----|-----------|--------|------------|-------------------|
| SP-05 | **No end-to-end trace sampling** | OpenTelemetry traces all requests; at scale, storage cost may be high. | OTEL collector configured with 512MB memory limiter. | v1.1 — Head-based sampling |
| SP-06 | **Alert rules not tuned for AI workloads** | Latency alerts may fire on expected LLM variance. | Warning severity for latency; only Critical for error rate. | v1.1 — AI-specific alert tuning |
| SP-07 | **No chaos engineering** | Failure modes not proactively tested. Resilience relies on unit test coverage. | Circuit breaker + bulkhead tested at unit level. | v2.0 — Litmus/Chaos Mesh |

---

## 6. Security & Responsible AI

### 6.1 AI Security
| ID | Limitation | Impact | Mitigation | Target Resolution |
|----|-----------|--------|------------|-------------------|
| SA-01 | **No adversarial robustness testing** | Vision model not tested against adversarial patches, FGSM, or PGD attacks. | Production deployment behind authenticated API reduces attack surface. | v1.2 — Adversarial training |
| SA-02 | **Prompt injection mitigation is basic** | LLM agents have no guardrails beyond `test_ai_validation.py` detection tests. | ApprovalPlugin flags suspicious tool calls. | v1.2 — Guardrails/NeMo |
| SA-03 | **No model access control** | Anyone with API access can invoke vision/prediction. No per-model RBAC. | API-level RBAC controls access to endpoints. | v1.2 — Model-level authz |
| SA-04 | **No output validation** | LLM outputs are accepted as-is. No structural or semantic validation of agent outputs. | Pydantic models validate inter-agent data. | v1.2 — Output validator plugin |

### 6.2 Fairness & Bias
| ID | Limitation | Impact | Mitigation | Target Resolution |
|----|-----------|--------|------------|-------------------|
| FB-01 | **No geographic fairness testing** | Defect detection accuracy may vary by region. No region-stratified test data. | Conservative 0.60 confidence threshold masks low-confidence predictions. | v1.3 — Region-stratified eval |
| FB-02 | **No tower-type fairness testing** | Guyed vs monopole vs lattice towers may have different detection characteristics. | None in v1.0. | v1.3 — Tower-type stratified eval |
| FB-03 | **No bias mitigation in prediction** | Heuristic predictors use fixed weights. No mechanism to detect or correct demographic bias. | Heuristics are transparent (documented weights). | v2.0 — Fairness-constrained training |

---

## 7. Documentation & Demo

### 7.1 Documentation Gaps
| ID | Limitation | Impact | Mitigation | Target Resolution |
|----|-----------|--------|------------|-------------------|
| DC-01 | **No model cards** | Missing standard ML documentation (training data, evaluation results, intended use). | Architecture docs partially cover this. | v1.1 — Model cards per subsystem |
| DC-02 | **No data sheet** | No documentation of training datasets, preprocessing, or labeling methodology. | Not applicable (heuristic/untrained models). | v2.0 — Data sheet |
| DC-03 | **No user-facing explainability guide** | End users have no documentation explaining how predictions are made. | API reference shows response formats. | v1.1 — User explainability guide |

### 7.2 Demo Constraints
| ID | Limitation | Impact | Mitigation | Target Resolution |
|----|-----------|--------|------------|-------------------|
| DM-01 | **Synthetic demo data** | All demo scenarios use seeded/mock data. No live connection to real towers. | Docker demo with pre-seeded database works offline. | Continuous — Real data as available |
| DM-02 | **GPU-dependent for real-time vision** | CPU demo is 342ms/image. Real-time drone feed requires GPU. | Demo plan specifies CPU is acceptable for 5-min demo. | v1.1 — GPU auto-detection |
| DM-03 | **Gemini API key required for agents** | Agent workflow demo requires internet + valid API key. | Architecture-only demo if API key unavailable. | v2.0 — Local LLM option |

---

## 8. Summary: Limitations by Severity

| Severity | Count | IDs |
|----------|-------|-----|
| 🔴 Critical | 3 | PR-01 (no trained ML), PR-05 (no anomaly detection), AG-01 (Gemini dependency) |
| 🟠 High | 8 | CV-05 (limited training data), CV-09 (CPU inference), PR-03 (stub predictors), PR-07 (random RUL), AG-09 (mock fallback), DT-05 (no physics sim), SP-02 (worker scaling), FB-01 (no fairness testing) |
| 🟡 Medium | 14 | CV-01 (YOLOv8n), CV-06 (class imbalance), CV-11 (no video), PR-02 (Prophet docs-only), PR-08 (no calibration), AG-05 (sequential), AG-10 (no tool timeout), DT-01 (no real-time), DT-04 (no pruning), SP-01 (scale min 2), SA-01 (no adversarial), DC-01 (no model cards), DM-02 (GPU needed) |
| 🟢 Low | 12 | CV-02 (no ONNX), CV-04 (no continual learning), CV-12 (no segmentation), PR-04 (hardcoded training), AG-07 (no memory), DT-06 (5-component), DT-08 (no IoT), SP-04 (no CDN), SA-04 (no output val), FB-03 (no bias mitigation), DC-03 (no user guide), DM-03 (API key) |

---

*This document is living — update as new limitations are discovered through evaluation, testing, and production operation.*
