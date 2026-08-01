"""
AeroTwin AI — Celery Beat Scheduler

Configures the periodic task schedule for Celery Beat. Defines cron
intervals for system maintenance tasks including metrics cleanup,
workflow expiry, temp file cleanup, and audit log archival.

Schedule:
- Metrics cleanup: every hour at minute 0
- Expired workflow cleanup: every 5 minutes
- Temp file cleanup: daily at 3:00 AM
- Audit log archival: weekly on Sunday at 2:00 AM
- Fleet prediction: daily at 4:00 AM (resolves towers from DB)
- Critical-asset prediction + alert: every 6 hours (resolves towers from DB)
- Scheduled report processing: every 15 minutes
- Ops: system metrics + alert rules every minute, component health every 5
  minutes, ops data pruning daily at 4:00 AM
"""

from celery.schedules import crontab

from app.workers.celery_app import celery_app
from app.workers.config import get_celery_settings

settings = get_celery_settings()

celery_app.conf.beat_schedule = {
    "cleanup-metrics-every-hour": {
        "task": "app.workers.tasks.cleanup_tasks.task_cleanup_old_metrics",
        "schedule": crontab(minute=0),
    },
    "cleanup-expired-workflows-every-5-minutes": {
        "task": "app.workers.tasks.cleanup_tasks.task_cleanup_expired_workflows",
        "schedule": crontab(minute="*/5"),
    },
    "cleanup-temp-files-daily": {
        "task": "app.workers.tasks.cleanup_tasks.task_cleanup_temp_files",
        "schedule": crontab(hour=3, minute=0),
    },
    "archive-audit-logs-weekly": {
        "task": "app.workers.tasks.cleanup_tasks.task_archive_audit_logs",
        "schedule": crontab(hour=2, minute=0, day_of_week=0),
    },
    "predict-fleet-daily": {
        "task": "app.workers.tasks.prediction_tasks.predict_fleet",
        "schedule": crontab(hour=4, minute=0),
    },
    "predict-critical-assets-every-6-hours": {
        "task": "app.workers.tasks.prediction_tasks.predict_and_alert",
        "schedule": crontab(hour="*/6", minute=0),
    },
    "process-scheduled-reports-every-15-minutes": {
        "task": "app.workers.tasks.report_tasks.task_process_scheduled_reports",
        "schedule": crontab(minute="*/15"),
    },
    # Phase D14: observability & SRE schedules
    "collect-system-metrics-every-minute": {
        "task": "app.workers.tasks.ops_tasks.task_collect_system_metrics",
        "schedule": crontab(minute="*"),
    },
    "evaluate-alert-rules-every-minute": {
        "task": "app.workers.tasks.ops_tasks.task_evaluate_alert_rules",
        "schedule": crontab(minute="*"),
    },
    "check-component-health-every-5-minutes": {
        "task": "app.workers.tasks.ops_tasks.task_check_component_health",
        "schedule": crontab(minute="*/5"),
    },
    "prune-ops-data-daily": {
        "task": "app.workers.tasks.ops_tasks.task_prune_ops_data",
        "schedule": crontab(hour=4, minute=0),
    },
}
