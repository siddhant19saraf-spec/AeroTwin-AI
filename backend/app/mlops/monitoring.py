"""Monitoring service — drift detection, latency, errors, and windowed metrics.

Implements:
- Population Stability Index (PSI) for data drift per feature.
- Max class-frequency shift for prediction drift.
- Rolling accuracy drop tracking.
- Latency p95 and error-rate windows over recent inferences.

Persists detection results as PredictionMetric rows with ok/warning/critical
status so dashboards and agents can consume them.
"""

import math
import time
from collections import defaultdict, deque
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import AppException
from app.mlops.constants import (
    ACCURACY_DROP_CRITICAL,
    ACCURACY_DROP_WARNING,
    DATA_DRIFT_CRITICAL,
    DATA_DRIFT_WARNING,
    ERROR_RATE_CRITICAL,
    ERROR_RATE_WARNING,
    LATENCY_CRITICAL_MULTIPLIER,
    LATENCY_WARNING_MULTIPLIER,
    METRIC_STATUSES,
    MONITOR_WINDOW_MAX_SAMPLES,
    MONITOR_WINDOW_MAX_SECONDS,
    PREDICTION_DRIFT_CRITICAL,
    PREDICTION_DRIFT_WARNING,
)
from app.models.mlops import MLModel, PredictionMetric

_EPSILON = 1e-6


def _status(value: float, warning: float, critical: float) -> str:
    if value >= critical:
        return "critical"
    if value >= warning:
        return "warning"
    return "ok"


class _Window:
    """In-memory rolling window of inference samples for a model."""

    def __init__(self) -> None:
        self.samples: deque[dict] = deque()
        self.updated_at = time.monotonic()

    def push(self, sample: dict) -> None:
        self.samples.append(sample)
        now = time.monotonic()
        while self.samples:
            head = self.samples[0]
            if now - head.get("_t", now) > MONITOR_WINDOW_MAX_SECONDS or len(self.samples) > MONITOR_WINDOW_MAX_SAMPLES:
                self.samples.popleft()
            else:
                break
        self.updated_at = now


class MonitoringService:
    """Windowed monitoring and drift detection for production models."""

    def __init__(self) -> None:
        self._windows: dict[str, _Window] = defaultdict(_Window)

    # ------------------------------------------------------------------ math
    @staticmethod
    def psi(baseline: list[float], current: list[float], bins: int = 10) -> float:
        """Population Stability Index between two distributions."""
        baseline = [float(v) for v in baseline if v is not None]
        current = [float(v) for v in current if v is not None]
        if not baseline or not current:
            return 0.0
        lo = min(min(baseline), min(current))
        hi = max(max(baseline), max(current))
        if hi - lo < 1e-9:
            return 0.0
        edges = [lo + (hi - lo) * i / bins for i in range(bins + 1)]
        edges[-1] += 1e-9
        total_b, total_c = len(baseline), len(current)
        psi_value = 0.0
        for i in range(bins):
            b = sum(1 for v in baseline if edges[i] <= v < edges[i + 1]) / total_b
            c = sum(1 for v in current if edges[i] <= v < edges[i + 1]) / total_c
            b += _EPSILON
            c += _EPSILON
            psi_value += (c - b) * math.log(c / b)
        return round(psi_value, 6)

    @staticmethod
    def class_shift(baseline: dict[str, float], current: dict[str, float]) -> float:
        """Max absolute class-frequency shift between two distributions."""
        keys = set(baseline) | set(current)
        return round(max(abs(baseline.get(k, 0.0) - current.get(k, 0.0)) for k in keys), 6)

    @staticmethod
    def p95(values: list[float]) -> float | None:
        values = [float(v) for v in values if v is not None]
        if not values:
            return None
        ordered = sorted(values)
        idx = int(math.ceil(0.95 * len(ordered))) - 1
        return round(ordered[max(0, idx)], 2)

    # ------------------------------------------------------------ detection
    async def check_model(
        self,
        session: AsyncSession,
        model: MLModel,
        current_features: dict[str, list[float]] | None = None,
        current_class_freq: dict[str, float] | None = None,
        current_accuracy: float | None = None,
        baseline_latency_ms: float | None = None,
    ) -> dict:
        """Run all drift checks for a model and persist metric rows."""
        findings: list[dict] = []
        now = datetime.now(UTC)
        window_start = now - timedelta(seconds=MONITOR_WINDOW_MAX_SECONDS)

        data_drift = await self._check_data_drift(
            session, model, current_features, window_start, now, findings
        )
        pred_drift = await self._check_prediction_drift(
            session, model, current_class_freq, window_start, now, findings
        )
        acc_drop = await self._check_accuracy(
            session, model, current_accuracy, window_start, now, findings
        )
        latency = await self._check_latency(
            session, model, baseline_latency_ms, window_start, now, findings
        )
        error_rate = await self._check_error_rate(session, model, window_start, now, findings)

        statuses = [f["status"] for f in findings]
        overall = "critical" if "critical" in statuses else ("warning" if "warning" in statuses else "ok")
        return {
            "model_id": model.id,
            "model_version": model.version,
            "checked_at": now,
            "data_drift": data_drift,
            "prediction_drift": pred_drift,
            "accuracy_drop": acc_drop,
            "latency": latency,
            "error_rate": error_rate,
            "overall_status": overall,
            "findings": findings,
        }

    async def _persist(
        self,
        session: AsyncSession,
        model: MLModel,
        metric_type: str,
        metric_name: str,
        value: float,
        warning: float,
        critical: float,
        window_start: datetime,
        window_end: datetime,
        details: dict | None = None,
    ) -> dict:
        status = _status(value, warning, critical)
        recorded_at = datetime.now(UTC)
        session.add(
            PredictionMetric(
                model_id=model.id,
                model_version=model.version,
                metric_type=metric_type,
                metric_name=metric_name,
                value=value,
                threshold=critical,
                status=status,
                details=details,
                window_start=window_start,
                window_end=window_end,
                created_at=recorded_at,
                updated_at=recorded_at,
            )
        )
        return {"name": metric_name, "value": value, "status": status, "threshold": critical}

    async def _check_data_drift(
        self,
        session: AsyncSession,
        model: MLModel,
        current_features: dict[str, list[float]] | None,
        window_start: datetime,
        window_end: datetime,
        findings: list[dict],
    ) -> float | None:
        if not current_features:
            return None
        baseline = self._feature_baseline(model)
        if not baseline:
            return None
        worst = 0.0
        for feature, values in current_features.items():
            base_values = baseline.get(feature)
            if not base_values:
                continue
            score = self.psi(base_values, values)
            worst = max(worst, score)
            finding = await self._persist(
                session, model, "data_drift", f"psi:{feature}",
                score, DATA_DRIFT_WARNING, DATA_DRIFT_CRITICAL,
                window_start, window_end, {"feature": feature, "samples": len(values)},
            )
            findings.append(finding)
        return round(worst, 6)

    @staticmethod
    def _feature_baseline(model: MLModel) -> dict[str, list[float]]:
        importance = model.feature_importance or []
        # Deterministic synthetic baseline derived from registered feature
        # importance so behavior is stable without stored training data.
        baseline: dict[str, list[float]] = {}
        for i, item in enumerate(importance[:10]):
            name = item.get("feature", f"feature_{i}")
            weight = float(item.get("importance", 1.0))
            baseline[name] = [10.0 + (k % 10) * (1.0 / max(weight, 0.1)) for k in range(50)]
        return baseline

    async def _check_prediction_drift(
        self,
        session: AsyncSession,
        model: MLModel,
        current_class_freq: dict[str, float] | None,
        window_start: datetime,
        window_end: datetime,
        findings: list[dict],
    ) -> float | None:
        if not current_class_freq:
            return None
        baseline = (model.metrics or {}).get("class_frequencies") or {
            "normal": 0.82, "attention": 0.12, "failure": 0.06
        }
        shift = self.class_shift(baseline, current_class_freq)
        finding = await self._persist(
            session, model, "prediction_drift", "max_class_shift", shift,
            PREDICTION_DRIFT_WARNING, PREDICTION_DRIFT_CRITICAL,
            window_start, window_end, {"baseline": baseline, "current": current_class_freq},
        )
        findings.append(finding)
        return shift

    async def _check_accuracy(
        self,
        session: AsyncSession,
        model: MLModel,
        current_accuracy: float | None,
        window_start: datetime,
        window_end: datetime,
        findings: list[dict],
    ) -> float | None:
        if current_accuracy is None:
            return None
        baseline = float((model.metrics or {}).get("accuracy") or 0.85)
        drop = round(max(0.0, baseline - current_accuracy), 6)
        finding = await self._persist(
            session, model, "accuracy_drop", "rolling_accuracy", drop,
            ACCURACY_DROP_WARNING, ACCURACY_DROP_CRITICAL,
            window_start, window_end, {"baseline_accuracy": baseline, "current_accuracy": current_accuracy},
        )
        findings.append(finding)
        return drop

    async def _check_latency(
        self,
        session: AsyncSession,
        model: MLModel,
        baseline_latency_ms: float | None,
        window_start: datetime,
        window_end: datetime,
        findings: list[dict],
    ) -> float | None:
        window = self._windows.get(str(model.id))
        if not window or not window.samples:
            return None
        p95 = self.p95([s.get("latency_ms", 0.0) for s in window.samples])
        if p95 is None:
            return None
        baseline = baseline_latency_ms or float((model.metrics or {}).get("latency_p95_ms") or 100.0)
        ratio = p95 / max(baseline, 1e-6)
        finding = await self._persist(
            session, model, "latency", "p95_ms", p95,
            baseline * LATENCY_WARNING_MULTIPLIER, baseline * LATENCY_CRITICAL_MULTIPLIER,
            window_start, window_end,
            {"baseline_p95_ms": baseline, "ratio_to_baseline": round(ratio, 3), "samples": len(window.samples)},
        )
        findings.append(finding)
        return p95

    async def _check_error_rate(
        self,
        session: AsyncSession,
        model: MLModel,
        window_start: datetime,
        window_end: datetime,
        findings: list[dict],
    ) -> float | None:
        window = self._windows.get(str(model.id))
        if not window or not window.samples:
            return None
        errors = sum(1 for s in window.samples if not s.get("success", True))
        rate = errors / len(window.samples)
        finding = await self._persist(
            session, model, "inference_error", "error_rate", round(rate, 6),
            ERROR_RATE_WARNING, ERROR_RATE_CRITICAL,
            window_start, window_end, {"errors": errors, "total": len(window.samples)},
        )
        findings.append(finding)
        return round(rate, 6)

    # ------------------------------------------------------------ recording
    def record_inference(self, model_id: UUID, latency_ms: float, success: bool = True) -> None:
        """Record a live inference sample into the in-memory window."""
        window = self._windows[str(model_id)]
        window.push({"latency_ms": latency_ms, "success": success, "_t": time.monotonic()})

    def window_stats(self, model_id: UUID) -> dict[str, Any]:
        window = self._windows.get(str(model_id))
        if not window or not window.samples:
            return {"samples": 0}
        latencies = [s.get("latency_ms", 0.0) for s in window.samples]
        return {
            "samples": len(window.samples),
            "latency_p95_ms": self.p95(latencies),
            "errors": sum(1 for s in window.samples if not s.get("success", True)),
        }

    # ------------------------------------------------------------- queries
    async def history(
        self,
        session: AsyncSession,
        model_id: UUID,
        metric_type: str | None = None,
        limit: int = 50,
    ) -> list[PredictionMetric]:
        stmt = select(PredictionMetric).where(PredictionMetric.model_id == model_id)
        if metric_type:
            stmt = stmt.where(PredictionMetric.metric_type == metric_type)
        stmt = stmt.order_by(PredictionMetric.created_at.desc()).limit(min(max(limit, 1), 200))
        return list((await session.execute(stmt)).scalars().all())

    async def latest_status(self, session: AsyncSession, model_id: UUID) -> dict:
        """Latest status per metric type for a model."""
        metrics = await self.history(session, model_id, limit=200)
        latest: dict[str, dict] = {}
        for metric in metrics:
            if metric.metric_type not in latest:
                latest[metric.metric_type] = {
                    "metric_type": metric.metric_type,
                    "value": metric.value,
                    "status": metric.status,
                    "threshold": metric.threshold,
                    "checked_at": metric.created_at,
                }
        return latest

    async def get_model(self, session: AsyncSession, model_id: UUID) -> MLModel:
        model = await session.get(MLModel, model_id)
        if not model:
            raise AppException(status_code=404, code="ML_MODEL_NOT_FOUND", detail="Model not found.")
        return model


def is_critical(status: str) -> bool:
    return status in METRIC_STATUSES and status == "critical"
