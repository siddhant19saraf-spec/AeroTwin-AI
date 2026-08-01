"""Health Forecaster — predicts health score trends over configurable horizons.

Uses exponential decay from current health state factoring in defects,
maintenance, and weather. Extensible to ML-based forecasting.
"""


from app.predict.config import get_predict_settings
from app.predict.models.enums import ForecastInterval
from app.predict.models.schemas import HealthForecast, PredictionInput
from app.twin.models.enums import HealthStatus


class HealthForecaster:
    """Forecasts health scores at configurable intervals.

    Current model: Exponential degradation from base health score.
    Future: Replace with Prophet/LSTM for time-series health prediction.
    """

    def __init__(self) -> None:
        self._settings = get_predict_settings()

    async def forecast(self, inp: PredictionInput) -> list[HealthForecast]:
        base_health = inp.health_score or 100.0
        results: list[HealthForecast] = []

        for interval_days in self._settings.forecast_intervals:
            interval = self._interval_from_days(interval_days)
            predicted = self._project_health(base_health, inp, interval_days)
            confidence = self._compute_confidence(interval_days, inp)
            factors = self._get_key_factors(inp)

            results.append(HealthForecast(
                interval=interval,
                days=interval_days,
                predicted_health_score=round(predicted, 2),
                health_status=self._classify_health(predicted).value,
                confidence_score=round(confidence, 4),
                key_factors=factors,
            ))

        return results

    def _project_health(self, base_health: float, inp: PredictionInput, days: int) -> float:
        defect_decay = len(inp.defects) * 0.5
        maintenance_decay = inp.overdue_maintenance_count * 2.0
        weather_decay = (inp.weather_deterioration_factor or 0.0) * 10.0
        annual_decay = inp.tower_age_years * 1.0

        total_annual_decay = defect_decay + maintenance_decay + weather_decay + annual_decay
        monthly_decay = total_annual_decay / 12.0
        projected = base_health - (monthly_decay * days / 30.0)
        return max(0.0, min(100.0, projected))

    def _compute_confidence(self, days: int, inp: PredictionInput) -> float:
        base = 0.85
        time_penalty = days / 365.0 * 0.25
        data_quality = 0.0
        if inp.days_since_last_inspection > 180:
            data_quality += 0.1
        return max(0.2, min(0.95, base - time_penalty - data_quality))

    def _get_key_factors(self, inp: PredictionInput) -> list[str]:
        factors = []
        if inp.defects:
            factors.append(f"Defect count: {len(inp.defects)}")
        if inp.health_score is not None:
            factors.append(f"Current health: {inp.health_score:.0f}/100")
        if inp.overdue_maintenance_count > 0:
            factors.append(f"Overdue maintenance: {inp.overdue_maintenance_count}")
        if inp.tower_age_years > 0:
            factors.append(f"Tower age: {inp.tower_age_years:.0f} years")
        if not factors:
            factors.append("Stable operating conditions")
        return factors

    def _classify_health(self, score: float) -> HealthStatus:
        if score >= 90:
            return HealthStatus.excellent
        if score >= 75:
            return HealthStatus.good
        if score >= 50:
            return HealthStatus.fair
        if score >= 25:
            return HealthStatus.poor
        return HealthStatus.critical

    def _interval_from_days(self, days: int) -> ForecastInterval:
        mapping = {7: ForecastInterval.next_week, 30: ForecastInterval.next_month,
                   90: ForecastInterval.next_quarter, 365: ForecastInterval.next_year}
        return mapping.get(days, ForecastInterval.next_month)
