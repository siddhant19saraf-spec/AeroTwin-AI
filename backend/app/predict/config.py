"""Predictive Maintenance Engine configuration — model paths, thresholds, intervals."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class PredictSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="AEROTWIN_PREDICT_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    predictor_type: str = "statistical"
    model_path: str = "models/predictive/latest.pkl"
    ensemble_enabled: bool = False

    failure_probability_threshold_critical: float = 0.80
    failure_probability_threshold_high: float = 0.60
    failure_probability_threshold_medium: float = 0.30

    rul_critical_days: int = 7
    rul_high_days: int = 30
    rul_medium_days: int = 90

    confidence_threshold_reportable: float = 0.60

    impact_repair_cost_per_hour: float = 150.0
    impact_downtime_cost_per_hour: float = 5000.0
    impact_risk_cost_factor: float = 0.15

    forecast_health_window_days: int = 365
    forecast_risk_window_days: int = 365
    forecast_default_intervals: list[int] = [7, 30, 90, 365]

    feature_use_defect_history_days: int = 365
    feature_use_inspection_history_days: int = 365
    feature_use_maintenance_history_days: int = 365

    cache_predictions_ttl_seconds: int = 300

    model_storage_path: str = "models/predictive/"
    max_ensemble_models: int = 5
    enable_explainability: bool = True
    enable_confidence_scoring: bool = True
    enable_business_impact: bool = True

    training_validation_split: float = 0.20
    training_test_split: float = 0.15
    training_early_stopping_rounds: int = 50
    training_max_epochs: int = 1000
    training_learning_rate: float = 0.01
    training_batch_size: int = 32
    training_random_seed: int = 42

    lru_cache_maxsize: int = 128

    @property
    def failure_thresholds(self) -> dict[str, float]:
        return {
            "critical": self.failure_probability_threshold_critical,
            "high": self.failure_probability_threshold_high,
            "medium": self.failure_probability_threshold_medium,
        }

    @property
    def forecast_intervals(self) -> list[int]:
        return self.forecast_default_intervals


_settings: PredictSettings | None = None


def get_predict_settings() -> PredictSettings:
    global _settings
    if _settings is None:
        _settings = PredictSettings()
    return _settings
