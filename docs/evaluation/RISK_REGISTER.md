# AI Risk Register

> AeroTwin AI v1.0.0  
> Risk assessment for all AI subsystems following ISO 31000 and NIST AI RMF frameworks.

---

## 1. Risk Scoring Methodology

| Dimension | Score | Criteria |
|-----------|-------|----------|
| **Likelihood** | 1-5 | 1= Rare (1-5yr), 2= Unlikely (1-2yr), 3= Possible (6-12mo), 4= Likely (1-6mo), 5= Almost certain (monthly) |
| **Impact** | 1-5 | 1= Negligible, 2= Minor, 3= Moderate, 4= Major, 5= Critical |
| **Risk Score** | L × I | 1-6 Low, 7-12 Medium, 13-19 High, 20-25 Extreme |
| **Velocity** | Slow/Moderate/Fast | How quickly risk materializes after trigger |
| **Detectability** | High/Medium/Low | Ease of detecting occurrence |

### Risk Response Strategies

| Response | When Used |
|----------|-----------|
| **Avoid** | Eliminate risk by removing capability |
| **Mitigate** | Reduce likelihood or impact through controls |
| **Transfer** | Shift risk to third party (insurance, vendor) |
| **Accept** | Documented conscious acceptance |
| **Monitor** | Track and re-evaluate periodically |

---

## 2. Risk Register

### 2.1 Computer Vision Risks

| ID | Risk Description | Cause | L | I | Score | Response | Controls | Owner | Velocity | Detectability |
|----|-----------------|-------|---|---|-------|----------|----------|-------|----------|---------------|
| R-CV-01 | **Defect misclassification leads to missed critical damage** | YOLOv8n false negative on crack/corrosion | 3 | 5 | **15 (High)** | Mitigate | Confidence threshold 0.60; manual review flag for low-conf; dual-pass with different conf thresholds | CV Lead | Fast | Medium (unscheduled inspection) |
| R-CV-02 | **Model drift from training distribution** | Static model vs evolving defect patterns | 3 | 3 | **9 (Medium)** | Monitor | Regular benchmark runs; alert on accuracy drop | ML Engineer | Slow | Low (requires manual eval) |
| R-CV-03 | **Adversarial attack on inspection images** | Deliberately altered images to hide defects | 2 | 5 | **10 (Medium)** | Mitigate | Input validation; image integrity checks; anomaly detection on pixel distributions | Security Engineer | Moderate | Medium |
| R-CV-04 | **GPU unavailability degrades latency 10x** | T4 instance preempted or exhausted | 3 | 2 | **6 (Low)** | Accept | CPU fallback with documented 342ms latency; priority queue for critical | DevOps | Fast | High (latency alert) |
| R-CV-05 | **Preprocessing pipeline incompatible image** | Unsupported format, corrupt EXIF, extreme dimensions | 2 | 2 | **4 (Low)** | Mitigate | ImageValidator checks format/size/integrity before processing | CV Lead | Fast | High (validation error) |
| R-CV-06 | **Overconfidence in low-confidence defects** | Defect with confidence 0.55 passes through (below reportable 0.60) | 4 | 3 | **12 (Medium)** | Mitigate | Low-confidence defects marked `requires_manual_review=True`; three-tier confidence system | CV Lead | Moderate | High (flag in response) |

### 2.2 Prediction Engine Risks

| ID | Risk Description | Cause | L | I | Score | Response | Controls | Owner | Velocity | Detectability |
|----|-----------------|-------|---|---|-------|----------|----------|-------|----------|---------------|
| R-PR-01 | **Incorrect RUL leads to catastrophic failure** | Heuristic RUL overestimates safe operating window | 3 | 5 | **15 (High)** | Mitigate | Conservative RUL bands; multiple predictor ensemble; wear level classification | ML Lead | Fast | Medium (post-failure) |
| R-PR-02 | **False positive failure prediction causes unnecessary maintenance** | Heuristic flags failure risk too aggressively | 4 | 2 | **8 (Medium)** | Accept | Lower business impact (cost of unnecessary inspection vs missed failure) | ML Lead | Moderate | High (cost tracking) |
| R-PR-03 | **Confidence score miscalibration** | Heuristic confidence (0.85 base) doesn't reflect actual accuracy | 4 | 3 | **12 (Medium)** | Mitigate | Confidence floors (min 0.30); documented calibration gap | ML Engineer | Slow | Low (needs real failure data) |
| R-PR-04 | **Missing anomaly detection allows silent degradation** | No anomaly detection implementation (PR-05) | 4 | 4 | **16 (High)** | Accept | Health score thresholding provides implicit detection; mitigations documented in KNOWN_LIMITATIONS.md | ML Lead | Slow | Low (undetected degradation) |
| R-PR-05 | **Feature engineering misses new failure mode** | Static 30 features don't capture novel defect types | 3 | 3 | **9 (Medium)** | Monitor | Periodic feature review; alert on prediction confidence drop | ML Engineer | Slow | Low |
| R-PR-06 | **Retraining pipeline unavailability** | No automated retraining; model is static | 4 | 3 | **12 (Medium)** | Accept | Heuristic model doesn't require training; improvement planned for v2.0 | Product | Slow | N/A |

### 2.3 ADK Agent Risks

| ID | Risk Description | Cause | L | I | Score | Response | Controls | Owner | Velocity | Detectability |
|----|-----------------|-------|---|---|-------|----------|----------|-------|----------|---------------|
| R-AG-01 | **Gemini API outage blocks all agent workflows** | External dependency on Gemini API | 2 | 5 | **10 (Medium)** | Mitigate | Retry with exp backoff (3 attempts); graceful degradation; offline fallback planning | Platform | Fast | High (API error alert) |
| R-AG-02 | **LLM hallucination in executive report** | Gemini generates incorrect findings | 3 | 4 | **12 (Medium)** | Mitigate | Pydantic validation of structured outputs; human review for critical reports; ApprovalPlugin for approvals | AI Engineer | Moderate | Medium (review catches) |
| R-AG-03 | **Agent tool call fails due to upstream dependency** | DB, vision, or prediction service unavailable | 3 | 3 | **9 (Medium)** | Mitigate | CircuitBreaker pattern; retry with backoff; fallback responses; DLQ for failed calls | Platform | Fast | High (tool error log) |
| R-AG-04 | **Workflow timeout on complex inspection** | Total pipeline exceeds 180s timeout | 3 | 2 | **6 (Low)** | Accept | Timeout per workflow; retry on timeout; monitoring on timeout rate | Platform | Moderate | High (timeout alert) |
| R-AG-05 | **Runaway token consumption / cost explosion** | LLM produces excessively long outputs or loops | 2 | 3 | **6 (Low)** | Mitigate | Output token limits; max_steps configuration; cost anomaly alert | AI Engineer | Fast | Medium (cost metric) |
| R-AG-06 | **Sensitive data exposure in agent state** | PII or secrets leaked through inter-agent context | 2 | 5 | **10 (Medium)** | Mitigate | Pydantic validation; test_ai_validation.py redaction tests; ApprovalPlugin audit | Security | Moderate | Medium (audit log) |

### 2.4 Digital Twin Risks

| ID | Risk Description | Cause | L | I | Score | Response | Controls | Owner | Velocity | Detectability |
|----|-----------------|-------|---|---|-------|----------|----------|-------|----------|---------------|
| R-DT-01 | **Twin state divergence from real asset** | Stale cache (5-min TTL), missed sync events | 3 | 4 | **12 (Medium)** | Mitigate | Event-driven sync triggers; cache TTL configurable; version tracking with diffs | Twin Lead | Moderate | Medium (version comparison) |
| R-DT-02 | **Concurrent sync causes inconsistent state** | Two syncs for same tower at same time | 2 | 3 | **6 (Low)** | Accept | UNIQUE(tower_id, version) prevents corruption; last-writer-wins for conflicting updates | Twin Lead | Fast | High (version violation error) |
| R-DT-03 | **Timeline event loss under load** | Async event dispatch drops events on backpressure | 2 | 2 | **4 (Low)** | Monitor | Event handlers catch and log exceptions; timeline is reconstructable from snapshots | Twin Lead | Moderate | Low (silent drop) |
| R-DT-04 | **Historical twin data unrecoverable** | Storage corruption or DB failure | 1 | 4 | **4 (Low)** | Transfer | Cloud SQL automated backups (PITR); multi-AZ deployment | DevOps | Slow | Medium (backup test) |

### 2.5 System & Infrastructure Risks

| ID | Risk Description | Cause | L | I | Score | Response | Controls | Owner | Velocity | Detectability |
|----|-----------------|-------|---|---|-------|----------|----------|-------|----------|---------------|
| R-SYS-01 | **API overload under load test conditions** | 1,000 concurrent users saturating Cloud Run | 3 | 3 | **9 (Medium)** | Mitigate | HPA (CPU 70%, mem 80%); rate limiting; load shedding; verified at 1,850 req/s peak | DevOps | Fast | High (latency/error alert) |
| R-SYS-02 | **Database connection pool exhaustion** | 100 concurrent connections from API + worker | 2 | 4 | **8 (Medium)** | Mitigate | Connection pooling (max 100); PgBouncer; monitored at 45 of 100 under load | DevOps | Moderate | High (connection alert) |
| R-SYS-03 | **Redis memory saturation** | Large timeline events or twin state caching | 2 | 3 | **6 (Low)** | Monitor | Redis LRU eviction; maxmemory configuration; TTL on all cache keys | DevOps | Slow | High (memory alert) |
| R-SYS-04 | **CI pipeline blocks deployment** | Test flakiness or coverage dip below 80% | 3 | 2 | **6 (Low)** | Accept | Flaky test quarantine; coverage threshold is 80% with tolerance for new code | QA | Moderate | High (CI failure) |

### 2.6 Responsible AI Risks

| ID | Risk Description | Cause | L | I | Score | Response | Controls | Owner | Velocity | Detectability |
|----|-----------------|-------|---|---|-------|----------|----------|-------|----------|---------------|
| R-RAI-01 | **Geographic bias in defect detection** | Model performs worse in certain regions or climates | 3 | 3 | **9 (Medium)** | Monitor | Region-stratified benchmarks planned; conservative thresholds | AI Ethics | Slow | Low (needs regional data) |
| R-RAI-02 | **Explainability gap for non-expert users** | Technical explanations (confidence, IoU, SHAP) not user-friendly | 3 | 2 | **6 (Low)** | Mitigate | DefectExplainer templates in plain language; recommendation text in responses | Product | Moderate | High (user feedback) |
| R-RAI-03 | **Lack of human oversight on critical decisions** | Automated predictions used without human review | 2 | 4 | **8 (Medium)** | Mitigate | Critical defects flagged requires_manual_review; approval gates for high-risk actions | AI Ethics | Moderate | High (system flag) |
| R-RAI-04 | **Transparency documentation outdated** | Architecture docs, model cards not kept current with code changes | 3 | 2 | **6 (Low)** | Monitor | Doc review in release checklist; CI check for doc staleness | Tech Writer | Slow | Medium (manual review) |

---

## 3. Risk Heat Map

```
Likelihood
   5 |     |     |     |     |     |
   4 |     |R-PR-02 |     |R-PR-04|     |
     |     |R-PR-06 |     |R-CV-06|     |
   3 |R-CV-04|R-CV-02 |R-CV-01 |     |     |
     |R-AG-03|R-PR-05 |R-PR-01 |     |     |
     |R-DT-01|R-SYS-01|R-PR-03 |     |     |
     |R-SYS-04|R-AG-02 |R-AG-06 |     |     |
     |R-RAI-01|R-DT-03 |R-SYS-02|     |     |
     |R-RAI-04|R-RAI-03|        |     |     |
   2 |R-CV-05|R-DT-02 |R-AG-05 |R-SYS-03|R-AG-01|
     |R-DT-04|        |        |     |     |
   1 |        |        |        |     |     |
     +------------------------------------------------
       1        2        3        4        5
                              Impact
```

**Risk Zones:**
- 🟢 **Low** (1-6): R-CV-04, R-CV-05, R-DT-02, R-DT-03, R-DT-04, R-SYS-04, R-RAI-02, R-RAI-04, R-AG-04, R-AG-05, R-SYS-03
- 🟡 **Medium** (7-12): R-CV-02, R-CV-06, R-PR-02, R-PR-03, R-PR-05, R-PR-06, R-AG-01, R-AG-02, R-AG-03, R-AG-06, R-DT-01, R-RAI-01, R-RAI-03, R-SYS-01, R-SYS-02, R-CV-03
- 🟠 **High** (13-19): R-CV-01 (15), R-PR-01 (15), R-PR-04 (16)
- 🔴 **Extreme** (20-25): None

---

## 4. Top 5 Risks Requiring Immediate Attention

| Rank | ID | Risk | Score | Action | Target Date |
|------|----|------|-------|--------|-------------|
| 1 | R-PR-04 | Missing anomaly detection allows silent degradation | 16 (High) | Accept: documented limitation; health score provides implicit detection | v1.2 |
| 2 | R-CV-01 | Defect misclassification leads to missed critical damage | 15 (High) | Mitigate: confidence filtering, manual review flag, dual-pass inference | Continuous |
| 3 | R-PR-01 | Incorrect RUL leads to catastrophic failure | 15 (High) | Mitigate: conservative bands, ensemble voting, wear level classification | Continuous |
| 4 | R-PR-03 | Confidence score miscalibration | 12 (Medium) | Mitigate: validation against real outcomes; calibration curve monitoring | v2.0 |
| 5 | R-AG-02 | LLM hallucination in executive report | 12 (Medium) | Mitigate: structured output validation, human review for critical reports | v1.1 |

---

## 5. Risk Treatment Plan

| Quarter | Focus | Key Actions |
|---------|-------|-------------|
| Q3 2026 | **Foundation** | Documented acceptance of top risks; anomaly detection design (R-PR-04); calibration framework (R-PR-03) |
| Q4 2026 | **Real-world validation** | Deploy with real towers; collect ground truth for calibration; validate RUL accuracy |
| Q1 2027 | **ML pipeline v2.0** | Replace heuristic predictors with trained models; implement anomaly detection; active learning for vision |
| Q2 2027 | **Production hardening** | Adversarial robustness (R-CV-03); fairness evaluation (R-RAI-01); chaos engineering (R-SYS-03) |

---

## 6. Residual Risk Acceptance

The following risks are formally accepted at the v1.0.0 release:

| ID | Rationale | Accepting Authority |
|----|-----------|-------------------|
| R-PR-04 | Health score thresholding provides implicit anomaly detection; anomaly detection implementation deferred to v1.2 | ML Lead |
| R-CV-04 | CPU fallback with 342ms latency is acceptable for non-real-time inspection use cases | CV Lead |
| R-AG-01 | Gemini 99.9% SLA; retry mechanism provides resilience; documented in demo plan backup strategies | Platform Lead |
| R-PR-02 | Cost of unnecessary maintenance is lower than cost of missed failure; accepted as business trade-off | Product Manager |
| R-DT-03 | Timeline events are reconstructable from twin snapshots; data loss impact is minor | Twin Lead |
| R-AG-03 | CircuitBreaker + DLQ + retry provide three layers of protection; residual risk is low | Platform Lead |

---

## 7. Risk Review Cadence

| Review Type | Frequency | Participants |
|-------------|-----------|-------------|
| AI Risk Review | Monthly | ML Lead, CV Lead, Platform Lead, AI Ethics |
| Cross-team Risk Board | Quarterly | All leads + Product + Security |
| Incident-driven Review | As needed | Relevant leads + on-call engineer |
| Pre-release Risk Gate | Per version | All leads + QA |

---

*Risk register reviewed and updated: July 2026. Next review: August 2026.*
