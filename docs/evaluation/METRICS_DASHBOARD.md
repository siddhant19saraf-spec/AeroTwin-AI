# AI Metrics Dashboard

> AeroTwin AI v1.0.0  
> Grafana dashboard reference and metric definitions

---

## 1. Dashboard Architecture

The AI Metrics Dashboard is composed of **3 dedicated Grafana dashboards** and **1 live Prometheus data source**:

| Dashboard | Focus | Refresh | Retention |
|-----------|-------|---------|-----------|
| AI Health | Subsystem health, errors, latency | 15s | 30d |
| AI Performance | Throughput, SLO conformance, cost | 30s | 90d |
| AI Quality | Accuracy, calibration, explainability | 1h | 365d |
| Production SLO | Business-level SLO attainment | 15s | 30d |

### 1.1 Metric Sources

| Source | Protocol | Endpoint | Data Types |
|--------|----------|----------|------------|
| Prometheus | HTTP scrape | `/api/v1/metrics` | Gauges, Counters, Histograms |
| OpenTelemetry | OTLP gRPC | `localhost:4317` | Traces, Metrics, Logs |
| Application logs | Structured JSON | Fluent Bit → GCP Logging | Events, Errors |
| Benchmark CI | GitHub Actions | `tests/performance/*` | Latency percentiles |

---

## 2. Metric Definitions

### 2.1 Computer Vision Metrics

| Metric Name | Type | Labels | Description |
|-------------|------|--------|-------------|
| `vision_inference_latency_ms` | Histogram | `device`, `model`, `image_size` | YOLO inference time per image |
| `vision_pipeline_latency_ms` | Histogram | `stage` | Per-stage pipeline timing |
| `vision_detections_total` | Counter | `defect_type`, `severity` | Defect detections by type |
| `vision_detections_before_nms` | Gauge | - | Raw detections before suppression |
| `vision_detections_after_nms` | Gauge | - | Detections after suppression |
| `vision_confidence_distribution` | Histogram | `defect_type` | Confidence score distribution |
| `vision_processing_success` | Counter | `status` | Success/failure counts |
| `vision_images_processed_total` | Counter | `pipeline` | Total images through pipeline |
| `vision_batch_size` | Gauge | - | Current batch processing size |
| `vision_model_load_state` | Gauge | `model_name` | 1=loaded, 0=unloaded |

### 2.2 Prediction Engine Metrics

| Metric Name | Type | Labels | Description |
|-------------|------|--------|-------------|
| `predict_inference_latency_ms` | Histogram | `predictor_type` | Per-predictor inference time |
| `predict_failure_probability` | Histogram | `asset_type`, `region` | Failure probability distribution |
| `predict_rul_days` | Gauge | `tower_id`, `component` | RUL estimate per asset |
| `predict_confidence_score` | Gauge | `predictor_type` | Confidence score per prediction |
| `predict_ensemble_agreement` | Gauge | - | Krippendorff's alpha across predictors |
| `predict_contributing_factors` | Counter | `factor_type` | Reason code distribution |
| `predict_requests_total` | Counter | `endpoint` | Prediction request count |
| `predict_anomalies_detected` | Counter | `anomaly_type` | Anomaly detection count |

### 2.3 ADK Agent Metrics

| Metric Name | Type | Labels | Description |
|-------------|------|--------|-------------|
| `agent_workflow_duration_seconds` | Histogram | `workflow_type`, `status` | Full workflow duration |
| `agent_step_duration_seconds` | Histogram | `agent_name`, `step_number` | Per-agent step duration |
| `agent_tool_call_latency_ms` | Histogram | `tool_name`, `status` | Tool call latency |
| `agent_tool_errors_total` | Counter | `tool_name`, `error_type` | Tool call errors |
| `agent_llm_token_usage` | Histogram | `agent_name`, `direction` | Token count (input/output) |
| `agent_recovery_attempts` | Counter | `strategy`, `outcome` | Recovery strategy outcomes |
| `agent_workflow_completed_total` | Counter | `status` | Workflow completion count |
| `agent_session_state_size` | Gauge | `state_key` | Session state size per key |
| `agent_llm_latency_ms` | Histogram | `model`, `agent_name` | LLM response time |
| `agent_plugin_actions` | Counter | `plugin_name`, `action` | Plugin callback invocations |

### 2.4 Digital Twin Metrics

| Metric Name | Type | Labels | Description |
|-------------|------|--------|-------------|
| `twin_sync_latency_ms` | Histogram | `stage` | Sync pipeline stage latency |
| `twin_health_score` | Gauge | `tower_id`, `component` | Per-tower health score |
| `twin_risk_score` | Gauge | `tower_id` | Per-tower risk score |
| `twin_risk_level` | Gauge | `level` | Risk level distribution |
| `twin_health_status` | Gauge | `status` | Health status distribution |
| `twin_version_current` | Gauge | `tower_id` | Current twin version |
| `twin_syncs_total` | Counter | `trigger_event` | Sync count by trigger |
| `twin_timeline_events_total` | Counter | `event_type` | Timeline event type count |
| `twin_state_integrity_errors` | Counter | `error_type` | State integrity violations |

### 2.5 System Performance Metrics

| Metric Name | Type | Labels | Description |
|-------------|------|--------|-------------|
| `http_request_duration_ms` | Histogram | `method`, `path`, `status` | API endpoint latency |
| `http_requests_total` | Counter | `method`, `path`, `status` | Request count |
| `http_requests_in_flight` | Gauge | `method` | Concurrent requests |
| `db_query_duration_ms` | Histogram | `query_type`, `table` | Database query latency |
| `db_connections_active` | Gauge | `pool` | Active DB connections |
| `websocket_connections_active` | Gauge | `channel` | Active WS connections |
| `websocket_frame_latency_ms` | Histogram | `event_type` | WS frame propagation |
| `dashboard_load_time_ms` | Gauge | `page` | Frontend load time |
| `celery_queue_depth` | Gauge | `queue` | Task queue depth |
| `celery_task_duration_ms` | Histogram | `task_name`, `status` | Celery task execution |
| `memory_usage_bytes` | Gauge | `service` | Process memory |
| `cpu_usage_percent` | Gauge | `service` | CPU utilization |

### 2.6 Responsible AI Metrics

| Metric Name | Type | Labels | Description |
|-------------|------|--------|-------------|
| `rai_explainability_coverage` | Gauge | `subsystem` | % of predictions with explanations |
| `rai_confidence_distribution` | Histogram | `subsystem` | Confidence score distribution |
| `rai_human_approval_requests` | Counter | `action_type`, `outcome` | HITL approval requests |
| `rai_sensitive_data_redacted` | Counter | `data_type` | PII/secret redaction events |
| `rai_prompt_injection_blocks` | Counter | `injection_type` | Prompt injection attempts blocked |
| `rai_fairness_disparity` | Gauge | `dimension`, `group` | Performance disparity across groups |

---

## 3. Grafana Dashboard Panels

### 3.1 AI Health Dashboard

```
Row: Vision Health
  ├── Panel: Vision Inference Latency (P50/P95/P99) - Time series
  ├── Panel: Detections by Defect Type - Bar chart
  ├── Panel: Pipeline Stage Breakdown - Stacked bar
  └── Panel: Processing Success Rate - Stat (%)

Row: Prediction Health
  ├── Panel: Predictor Latency Comparison - Bar chart
  ├── Panel: RUL Distribution by Wear Level - Histogram
  ├── Panel: Confidence Score Distribution - Heatmap
  └── Panel: Ensemble Agreement Trend - Time series

Row: Agent Health
  ├── Panel: Workflow Duration (P50/P95/P99) - Time series
  ├── Panel: Agent Step Duration Breakdown - Stacked bar
  ├── Panel: Tool Error Rate by Tool - Bar chart
  └── Panel: Token Usage per Workflow - Stat + gauge

Row: Digital Twin Health
  ├── Panel: Sync Latency by Stage - Bar chart
  ├── Panel: Active Tower Health Distribution - Gauge grid
  ├── Panel: Risk Level Distribution - Pie chart
  └── Panel: State Integrity Errors - Stat alert

Row: System Health
  ├── Panel: API Latency (P50/P95/P99) - Time series
  ├── Panel: Error Rate by Endpoint - Table
  ├── Panel: Queue Depth - Time series
  ├── Panel: Resource Usage (CPU/Mem) - Time series
  └── Panel: SLO Conformance - Stat list
```

### 3.2 AI Performance Dashboard

```
Row: Throughput
  ├── Panel: Requests per Second - Time series
  ├── Panel: Active Users - Gauge
  ├── Panel: AI Workflows per Minute - Time series
  └── Panel: Images Processed per Minute - Time series

Row: Latency SLOs
  ├── Panel: Vision SLO Attainment - Table (green/red)
  ├── Panel: Prediction SLO Attainment - Table (green/red)
  ├── Panel: API SLO Attainment - Table (green/red)
  └── Panel: Agent SLO Attainment - Table (green/red)

Row: Cost
  ├── Panel: Inference Cost per Operation - Bar chart
  ├── Panel: Monthly Cost Breakdown - Pie chart
  ├── Panel: Cost per Inspection - Time series
  └── Panel: ROI per Inspection - Time series
```

### 3.3 AI Quality Dashboard

```
Row: Accuracy
  ├── Panel: Vision Precision/Recall/F1 by Class - Bar chart
  ├── Panel: Prediction Calibration Curve - Scatter
  ├── Panel: RUL Error by Range - Box plot
  └── Panel: Agent Task Success Rate - Stat list

Row: Explainability
  ├── Panel: Explainability Coverage by Subsystem - Bar chart
  ├── Panel: Top Contributing Factors - Word cloud
  ├── Panel: Reason Code Distribution - Pie chart
  └── Panel: Confidence vs Accuracy - Scatter

Row: Fairness
  ├── Panel: Performance by Region - Bar chart
  ├── Panel: Performance by Tower Type - Bar chart
  ├── Panel: Performance by Weather Condition - Bar chart
  └── Panel: Disparity Alert - Table (red flags)
```

---

## 4. Prometheus Recording Rules

```yaml
# SLO burn rate alerts
groups:
  - name: aerotwin_ai_slo
    rules:
      - record: slo:vision_latency_p95:ratio_30d
        expr: |
          histogram_quantile(0.95,
            sum(rate(vision_inference_latency_ms_bucket[30d])) by (le)
          ) / 500
      - record: slo:predict_latency_p95:ratio_30d
        expr: |
          histogram_quantile(0.95,
            sum(rate(predict_inference_latency_ms_bucket[30d])) by (le)
          ) / 100
      - record: slo:agent_workflow_p95:ratio_30d
        expr: |
          histogram_quantile(0.95,
            sum(rate(agent_workflow_duration_seconds_bucket[30d])) by (le)
          ) / 120
```

## 5. Alert Rules

| Alert Name | Condition | Severity | Channel |
|-----------|-----------|----------|---------|
| VisionLatencyHigh | P95 > 1000ms for 5min | Warning | #ai-alerts |
| PredictLatencyHigh | P95 > 500ms for 5min | Warning | #ai-alerts |
| AgentWorkflowFailed | Success rate < 80% for 10min | Critical | #oncall |
| AgentStepStuck | Step duration > 60s for 3 consecutive | Warning | #ai-alerts |
| ToolErrorSpike | Tool error rate > 10% for 5min | Critical | #oncall |
| TwinSyncFailure | Sync error rate > 5% for 5min | Warning | #ai-alerts |
| HealthScoreDrop | Any tower health drops > 20 points | Info | #operations |
| CalibrationDrift | ECE > 0.15 for 7d rolling | Warning | #ml-team |
| FairnessDisparity | Performance gap > 10% across groups | Warning | #ethics |
| CostAnomaly | Inference cost > 2x baseline | Info | #finops |

---

## 6. Metric Export Format

All metrics are exported via the Prometheus `/metrics` endpoint:

```python
# app/metrics/collector.py
from prometheus_client import Histogram, Counter, Gauge, generate_latest

vision_latency = Histogram(
    "vision_inference_latency_ms",
    "YOLO inference latency in milliseconds",
    ["device", "model", "image_size"],
    buckets=(50, 100, 200, 300, 500, 1000, 2000, 5000),
)

predict_latency = Histogram(
    "predict_inference_latency_ms",
    "Prediction inference latency",
    ["predictor_type"],
    buckets=(5, 10, 25, 50, 100, 250, 500),
)

agent_duration = Histogram(
    "agent_workflow_duration_seconds",
    "Full agent workflow duration",
    ["workflow_type", "status"],
    buckets=(10, 30, 60, 120, 180, 300, 600),
)
```

---

## 7. Integration Points

| System | Integration | Data Flow |
|--------|------------|-----------|
| GitHub Actions CI | Benchmark results → JSON → Prometheus pushgateway | On pipeline completion |
| Locust Load Tests | Live metrics → Prometheus | During test runs |
| Application | Prometheus client library | Real-time metric export |
| OpenTelemetry | OTLP exporter → OTEL collector → Prometheus | Trace-derived metrics |
| Grafana | Prometheus data source | Dashboard rendering |
| PagerDuty | Alertmanager webhook | On-call escalation |

---

## 8. Dashboard Access

| Environment | URL | Auth |
|-------------|-----|------|
| Development | `http://localhost:3000/d/ai-health` | Admin/Admin |
| Staging | `https://grafana.staging.aerotwin.ai/d/ai-health` | SSO (G Suite) |
| Production | `https://grafana.aerotwin.ai/d/ai-health` | SSO (G Suite) |

---

*Dashboard configuration files: `infrastructure/grafana/dashboard.json`*
