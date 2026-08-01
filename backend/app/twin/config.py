"""Digital Twin Engine configuration — health weights, risk thresholds, sync settings."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class TwinSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="AEROTWIN_TWIN_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    health_weight_structural: float = 0.30
    health_weight_electrical: float = 0.15
    health_weight_environmental: float = 0.10
    health_weight_defect_history: float = 0.20
    health_weight_inspection_quality: float = 0.10
    health_weight_maintenance_delay: float = 0.10
    health_weight_weather_impact: float = 0.05

    health_penalty_critical: float = 15.0
    health_penalty_high: float = 8.0
    health_penalty_medium: float = 3.0
    health_penalty_low: float = 1.0

    health_decay_per_day: float = 0.02
    health_boost_per_inspection: float = 0.5

    risk_threshold_critical: float = 80.0
    risk_threshold_high: float = 60.0
    risk_threshold_medium: float = 40.0
    risk_threshold_low: float = 20.0

    risk_weight_severity: float = 0.40
    risk_weight_density: float = 0.20
    risk_weight_health: float = 0.20
    risk_weight_maintenance_delay: float = 0.10
    risk_weight_weather: float = 0.10

    timeline_max_events_per_page: int = 100
    timeline_default_page_size: int = 20

    sync_enabled: bool = True
    sync_auto_version: bool = True
    sync_create_snapshot_on_inspection: bool = True
    sync_create_snapshot_on_maintenance: bool = True
    sync_emit_events: bool = True

    cache_twin_ttl_seconds: int = 300
    cache_health_ttl_seconds: int = 120

    @property
    def health_weights(self) -> dict[str, float]:
        return {
            "structural": self.health_weight_structural,
            "electrical": self.health_weight_electrical,
            "environmental": self.health_weight_environmental,
            "defect_history": self.health_weight_defect_history,
            "inspection_quality": self.health_weight_inspection_quality,
            "maintenance_delay": self.health_weight_maintenance_delay,
            "weather_impact": self.health_weight_weather_impact,
        }

    @property
    def risk_weights(self) -> dict[str, float]:
        return {
            "severity": self.risk_weight_severity,
            "density": self.risk_weight_density,
            "health": self.risk_weight_health,
            "maintenance_delay": self.risk_weight_maintenance_delay,
            "weather": self.risk_weight_weather,
        }


_settings: TwinSettings | None = None


def get_twin_settings() -> TwinSettings:
    global _settings
    if _settings is None:
        _settings = TwinSettings()
    return _settings
