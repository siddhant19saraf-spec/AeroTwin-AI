"""
AeroTwin AI — Celery Application

Central Celery application instance for background task processing.
Configures task routing, serialization, and worker behavior.

Design:
- Singleton Celery app with settings-based configuration
- Auto-discovery of task modules
- Queue-based routing for different workload types
- Integration with Redis for broker and result backend
"""

from celery import Celery

from app.workers.config import get_celery_settings

settings = get_celery_settings()

celery_app = Celery(
    "aerotwin",
    broker=settings.broker_url,
    backend=settings.result_backend,
)

celery_app.conf.update(
    task_serializer=settings.task_serializer,
    result_serializer=settings.result_serializer,
    accept_content=settings.accept_content,
    timezone=settings.timezone,
    enable_utc=settings.enable_utc,
    task_track_started=settings.task_track_started,
    task_time_limit=settings.task_time_limit,
    task_soft_time_limit=settings.task_soft_time_limit,
    worker_max_tasks_per_child=settings.worker_max_tasks_per_child,
    worker_prefetch_multiplier=settings.worker_prefetch_multiplier,
    task_routes=settings.task_routes,
    beat_schedule=settings.beat_schedule,
    task_always_eager=settings.task_always_eager,
)

celery_app.autodiscover_tasks(["app.workers.tasks"])
