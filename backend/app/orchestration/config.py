from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class OrchestrationSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="AEROTWIN_ORCH_",
        env_file=".env",
        extra="ignore",
    )

    max_active_workflows: int = Field(default=100, ge=1, le=1000)
    default_workflow_timeout: int = Field(default=600, ge=30, le=3600)
    max_retries_default: int = Field(default=3, ge=0, le=10)
    enable_scheduler: bool = Field(default=True)
    enable_metrics: bool = Field(default=True)
    enable_audit: bool = Field(default=True)
    enable_notifications: bool = Field(default=True)
    workflow_cleanup_interval: int = Field(default=300, ge=60)
    max_workflow_history: int = Field(default=10000, ge=100)


@lru_cache
def get_orchestration_settings() -> OrchestrationSettings:
    return OrchestrationSettings()
