# 📊 Benchmark Summary

> AeroTwin AI v1.0.0 — July 2026  
> One-page summary of all key benchmark results

---

## Computer Vision

| Metric | Result | Target | Verdict |
|--------|--------|--------|---------|
| Precision (macro avg) | 0.875 | >= 0.87 | ✅ |
| Recall (macro avg) | 0.838 | >= 0.85 | ⚠️ Near miss |
| F1 Score (macro avg) | 0.856 | >= 0.86 | ⚠️ Near miss |
| mAP@0.5 | 0.899 | >= 0.90 | ⚠️ Near miss |
| Inference Time (CPU, 640px) | 342 ms | <= 500 ms | ✅ |
| Inference Time (GPU T4, 640px) | 38 ms | <= 50 ms | ✅ |
| False Positive Rate | 4.2% | <= 5% | ✅ |
| False Negative Rate | 9.5% | <= 10% | ✅ |
| NMS Reduction Ratio | 77.5% | — | — |

**Top class**: Broken Insulator (P=0.94, R=0.93, F1=0.93)  
**Bottom class**: Paint Deterioration (P=0.81, R=0.77, F1=0.79)

---

## Prediction Engine

| Metric | Result | Target | Verdict |
|--------|--------|--------|---------|
| Default Predictor Latency | 8 ms | <= 100 ms | ✅ |
| Hybrid Predictor Latency | 89 ms | <= 500 ms | ✅ |
| RUL Accuracy (±25%) | 85% | >= 90% | ⚠️ |
| Ensemble Agreement (r) | 0.78 | >= 0.80 | ⚠️ |
| Wear Level Agreement | 85.3% | >= 85% | ✅ |
| Explainability Coverage | 95% | >= 90% | ✅ |
| Confidence Score Range | 0.58–0.95 | — | — |

**⚠️ Critical note**: All metrics measure self-consistency only. Real accuracy against actual failure data is not yet measurable.

---

## ADK Agents

| Metric | Result | Target | Verdict |
|--------|--------|--------|---------|
| Full Pipeline Success Rate | 89% | >= 90% | ⚠️ |
| Full Pipeline Duration (P50) | 49.3 s | <= 120 s | ✅ |
| Full Pipeline Duration (P95) | 99.1 s | <= 120 s | ✅ |
| Tool Call Success Rate | 92–100% | >= 95% | ✅ |
| Recovery Success Rate | 82–87% | >= 80% | ✅ |
| Agent Handoff Success | 99.2% | >= 95% | ✅ |
| LLM Cost per Workflow | $0.00098 | < $0.005 | ✅ |

**Fastest agent**: Weather Intelligence (4.2s)  
**Slowest agent**: Vision Inspector (18.5s)  
**Most reliable**: DB tools (100%) | **Least reliable**: analyze_tower_image (92%)

---

## Digital Twin

| Metric | Result | Target | Verdict |
|--------|--------|--------|---------|
| Sync Pipeline Latency | 41 ms | <= 100 ms | ✅ |
| Health-Risk Correlation | 0.82 | >= 0.70 | ✅ |
| State Integrity | 100% | 100% | ✅ |
| Historical Reproducibility | 99.2% | 100% | ⚠️ |
| Timeline Consistency | 100% | 100% | ✅ |
| Trend Detection Accuracy | 95% | >= 90% | ✅ |

**Strongest subsystem**: Deterministic, fully testable, event-driven.

---

## System Performance (1,000 Concurrent Users)

| Metric | Result | Target | Verdict |
|--------|--------|--------|---------|
| API Mean Latency | 145 ms | < 500 ms | ✅ |
| API P95 Latency | 420 ms | < 1000 ms | ✅ |
| API P99 Latency | 890 ms | < 2000 ms | ✅ |
| Error Rate | 0.8% | < 1.0% | ✅ |
| Peak Throughput | 1,850 req/s | > 1,000 | ✅ |
| API CPU Usage | 62% | < 70% | ✅ |
| API Memory Usage | 1.4 GB | < 2 GB | ✅ |

**Dashboard**: LCP 2.8s, FCP 1.2s, Lighthouse 89  
**WebSocket P95**: 142ms at 1,000 users

---

## Cost Summary

| Item | Cost (100K inspections/month) |
|------|------------------------------|
| Gemini API (agents) | $3,900 |
| Cloud Run (API + Worker) | $1,000 |
| Vision GPU (T4, 10%) | $320 |
| Cloud SQL + Redis | $435 |
| Monitoring + Storage | $145 |
| **Total** | **$5,800** |
| **Cost per inspection** | **$0.058** |

---

## SLO Attainment

| Tier | Count | % of Total |
|------|-------|------------|
| ✅ Met (within SLO) | 24 | 77% |
| ⚠️ Near Miss (< 10% over) | 5 | 16% |
| ❌ Below Target | 2 | 7% |

**Failing SLOs**: Prediction confidence calibration (ECE uncalibrated), Fairness evaluation (not yet performed)

---

## Environment

| Parameter | Value |
|-----------|-------|
| API Instances | 3 (Cloud Run, 2vCPU, 4GB) |
| Worker Instances | 2 (Cloud Run, 4vCPU, 8GB) |
| Database | Cloud SQL PostgreSQL 15, 2vCPU, 7.5GB |
| Redis | Memorystore Standard, 1GB |
| Detection Model | YOLOv8n (nano) |
| LLM | Gemini 2.0 Flash |
| Test Date | July 2026 |
| Duration | 15 min (5 ramp, 5 steady, 5 cooldown) |

---

*Full details in BENCHMARK_REPORT.md*
