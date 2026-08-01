"""Risk Forecaster — predicts risk scores over configurable time horizons.

Uses exponential decay/projection from current risk state.
ML-based forecasters can replace this via the same interface.
"""

import math

from app.predict.config import get_predict_settings
from app.predict.models.enums import ForecastInterval
from app.predict.models.schemas import PredictionInput, RiskForecast
from app.twin.models.enums import RiskLevel


class RiskForecaster:
    """Forecasts risk scores at configurable intervals.

    Current model: Exponential degradation from base risk.
    Future: Replace with LSTM/Transformer for time-series risk prediction.
    """

    def __init__(self) -> None:
        self._settings = get_predict_settings()

    async def forecast(self, inp: PredictionInput) -> list[RiskForecast]:
        base_risk = self._compute_base_risk(inp)
        results: list[RiskForecast] = []

        for interval_days in self._settings.forecast_intervals:
            interval = self._interval_from_days(interval_days)
            predicted = self._project_risk(base_risk, interval_days)
            confidence = self._compute_confidence(interval_days, inp)
            drivers = self._get_key_drivers(inp, interval_days)

            results.append(RiskForecast(
                interval=interval,
                days=interval_days,
                predicted_risk_score=round(predicted, 2),
                risk_level=self._classify_risk(predicted).value,
                confidence_score=round(confidence, 4),
                key_drivers=drivers,
            ))

        return results

    def _compute_base_risk(self, inp: PredictionInput) -> float:
        health_risk = (100.0 - (inp.health_score or 100.0)) * 0.3
        defect_risk = len(inp.defects) * 5.0
        maintenance_risk = inp.overdue_maintenance_count * 10.0
        weather_risk = (inp.weather_deterioration_factor or 0.0) * 50.0
        return min(100.0, health_risk + defect_risk + maintenance_risk + weather_risk)

    def _project_risk(self, base_risk: float, days: int) -> float:
        if base_risk == 0:
            return 0.0
        growth = base_risk * (1.0 - math.exp(-days / 180.0))
        projected = base_risk + growth
        return min(100.0, projected)

    def _compute_confidence(self, days: int, inp: PredictionInput) -> float:
        base = 0.90
        time_penalty = days / 365.0 * 0.3
        data_quality = 0.0
        if inp.days_since_last_inspection > 180:
            data_quality += 0.1
        if inp.overdue_maintenance_count > 3:
            data_quality += 0.1
        return max(0.2, min(0.95, base - time_penalty - data_quality))

    def _get_key_drivers(self, inp: PredictionInput, days: int) -> list[str]:
        drivers = []
        if inp.defects:
            drivers.append(f"Current defects: {len(inp.defects)}")
        if inp.health_score is not None and inp.health_score < 60:
            drivers.append(f"Health score: {inp.health_score:.0f}")
        if inp.overdue_maintenance_count > 0:
            drivers.append(f"Overdue maintenance: {inp.overdue_maintenance_count}")
        if not drivers:
            drivers.append("Stable operating conditions")
        return drivers

    def _classify_risk(self, score: float) -> RiskLevel:
        if score >= 80:
            return RiskLevel.critical
        if score >= 60:
            return RiskLevel.high
        if score >= 40:
            return RiskLevel.medium
        if score >= 20:
            return RiskLevel.low
        return RiskLevel.negligible

    def _interval_from_days(self, days: int) -> ForecastInterval:
        mapping = {7: ForecastInterval.next_week, 30: ForecastInterval.next_month,
                   90: ForecastInterval.next_quarter, 365: ForecastInterval.next_year}
        return mapping.get(days, ForecastInterval.next_month)
