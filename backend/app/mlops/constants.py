"""MLOps domain constants — model lifecycle states, drift thresholds, windowing."""

MODEL_STATES = ("experimental", "staging", "production", "deprecated", "archived")

MODEL_FAMILIES = ("vision", "prediction", "classification", "other")

DATASET_TYPES = (
    "inspection_images",
    "annotated_images",
    "telemetry",
    "maintenance_history",
    "twin_snapshots",
    "other",
)

DATASET_STATUSES = ("draft", "ready", "archived")

TRAINING_STATUSES = ("queued", "running", "succeeded", "failed", "cancelled")

DEPLOYMENT_STRATEGIES = ("stable", "canary", "ab")

METRIC_TYPES = (
    "accuracy_drop",
    "concept_drift",
    "data_drift",
    "prediction_drift",
    "latency",
    "inference_error",
)

METRIC_STATUSES = ("ok", "warning", "critical")

ALLOWED_STATE_TRANSITIONS: dict[str, set[str]] = {
    "experimental": {"staging", "archived"},
    "staging": {"production", "experimental", "archived"},
    "production": {"deprecated", "experimental"},
    "deprecated": {"archived", "experimental"},
    "archived": {"experimental"},
}

# Monitoring thresholds.
DATA_DRIFT_WARNING = 0.10  # PSI
DATA_DRIFT_CRITICAL = 0.25  # PSI
PREDICTION_DRIFT_WARNING = 0.05  # max class frequency shift
PREDICTION_DRIFT_CRITICAL = 0.15
ACCURACY_DROP_WARNING = 0.03
ACCURACY_DROP_CRITICAL = 0.05
LATENCY_WARNING_MULTIPLIER = 1.5  # vs baseline p95
LATENCY_CRITICAL_MULTIPLIER = 2.5
ERROR_RATE_WARNING = 0.02
ERROR_RATE_CRITICAL = 0.05

# Rolling inference window for monitoring (record count / duration).
MONITOR_WINDOW_MAX_SAMPLES = 200
MONITOR_WINDOW_MAX_SECONDS = 3600.0
