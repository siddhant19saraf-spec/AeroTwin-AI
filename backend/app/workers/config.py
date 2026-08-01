"""
AeroTwin AI — Celery Worker Configuration

Typed configuration for Celery message broker, result backend, task
routing, queue definitions, and beat schedule. Loaded from environment
variables with AEROTWIN_CELERY_ prefix.

Design:
- Single CelerySettings class with all Celery-related env vars
- Queue-based routing for different workload types
- Automatic task → queue mapping via task_routes
- lru_cache singleton pattern (matches app.config)
"""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class CelerySettings(BaseSettings):
    model_config: SettingsConfigDict = SettingsConfigDict(
        env_prefix="AEROTWIN_CELERY_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    broker_url: str = Field(default="redis://localhost:6379/0")
    result_backend: str = Field(default="redis://localhost:6379/1")
    task_serializer: str = Field(default="json")
    result_serializer: str = Field(default="json")
    accept_content: list[str] = Field(default=["json"])
    timezone: str = Field(default="UTC")
    enable_utc: bool = Field(default=True)
    task_track_started: bool = Field(default=True)
    task_time_limit: int = Field(default=3600)
    task_soft_time_limit: int = Field(default=3000)
    worker_max_tasks_per_child: int = Field(default=200)
    worker_prefetch_multiplier: int = Field(default=4)
    task_always_eager: bool = Field(default=False)

    image_queue: str = Field(default="images")
    inspection_queue: str = Field(default="inspections")
    notification_queue: str = Field(default="notifications")
    report_queue: str = Field(default="reports")
    agent_queue: str = Field(default="agents")
    default_queue: str = Field(default="default")
    retry_queue: str = Field(default="retry")

    task_routes: dict = Field(default={
        "app.workers.tasks.image_*": {"queue": "images"},
        "app.workers.tasks.inspection_*": {"queue": "inspections"},
        "app.workers.tasks.notification_*": {"queue": "notifications"},
        "app.workers.tasks.report_*": {"queue": "reports"},
        "app.workers.tasks.agent_*": {"queue": "agents"},
        "app.workers.tasks.prediction_*": {"queue": "predictions"},
    })

    beat_schedule: dict = Field(default={})


@lru_cache
def get_celery_settings() -> CelerySettings:
    return CelerySettings()
