"""Background worker modules for async task processing."""

import logging

logger = logging.getLogger(__name__)

_celery_app = None


def get_celery_app():
    """Lazy-load Celery app to avoid import errors when Celery is not installed."""
    global _celery_app
    if _celery_app is None:
        try:
            from app.workers.celery_app import celery_app as app
            _celery_app = app
        except ImportError as e:
            logger.warning("Celery workers not available: %s", e)
            _celery_app = None
    return _celery_app


celery_app = get_celery_app()

__all__ = ["celery_app", "get_celery_app"]
