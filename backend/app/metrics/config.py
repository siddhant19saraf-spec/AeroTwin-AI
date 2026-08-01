from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class MetricsSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="AEROTWIN_METRICS_",
        env_file=".env",
        extra="ignore",
    )

    max_metrics_per_name: int = Field(default=10000, ge=100)
    retention_hours: int = Field(default=24, ge=1, le=720)
    enable_system_metrics: bool = Field(default=True)
    collection_interval_seconds: int = Field(default=30, ge=5)


@lru_cache
def get_metrics_settings() -> MetricsSettings:
    return MetricsSettings()
