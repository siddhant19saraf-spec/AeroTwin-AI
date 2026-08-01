"""
AeroTwin AI — Enterprise Logging Configuration

Configures structured logging using structlog with JSON output for
production and colored console output for development. Integrates with
Sentry for error tracking. Every log entry carries the correlation ID
(request_id) from middleware context vars.

Design decisions:
- structlog over standard logging: structured JSON output, context vars,
  zero-allocation rendering, and chain-of-thought processors.
- Correlation IDs via structlog.contextvars — propagated automatically
  across async boundaries.
- Debug-level SQLAlchemy logging only in development.
- Sentry integration for production error tracking with 20% tracing.
"""

import logging
import sys

import structlog

from app.config import Settings
from app.observability.logs import capture_processor


def setup_logging(settings: Settings) -> None:
    """Configure structured logging for the application.

    Must be called once during application startup. Configures both
    structlog and standard library logging for third-party library
    compatibility.

    Args:
        settings: Application settings containing log level and format.
    """
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)

    shared_processors: list[structlog.types.Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        structlog.processors.CallsiteParameterAdder(
            parameters=[
                structlog.processors.CallsiteParameter.FUNC_NAME,
                structlog.processors.CallsiteParameter.LINENO,
                structlog.processors.CallsiteParameter.PATHNAME,
                structlog.processors.CallsiteParameter.MODULE,
            ],
        ),
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.UnicodeDecoder(),
        capture_processor,
    ]

    if settings.log_format == "json":
        renderer: structlog.types.Processor = structlog.processors.JSONRenderer(
            sort_keys=True,
        )
    else:
        renderer = structlog.dev.ConsoleRenderer(
            colors=True,
            force_colors=True,
            pad_level=True,
            exception_formatter=structlog.dev.plain_traceback,
        )

    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            *shared_processors,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    formatter = structlog.stdlib.ProcessorFormatter(
        foreign_pre_chain=shared_processors,
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            renderer,
        ],
    )

    handler = logging.StreamHandler(stream=sys.stdout)
    handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.addHandler(handler)
    root_logger.setLevel(log_level)

    _configure_third_party_loggers(handler, formatter, settings)

    if settings.sentry_dsn:
        _configure_sentry(settings)


def _configure_third_party_loggers(
    handler: logging.Handler,
    formatter: logging.Formatter,
    settings: Settings,
) -> None:
    """Redirect third-party library logs through structlog-formatted handler."""
    loggers_to_configure = [
        "uvicorn.access",
        "uvicorn.error",
        "sqlalchemy.engine",
        "alembic",
        "httpx",
        "google.cloud",
    ]

    for logger_name in loggers_to_configure:
        lib_logger = logging.getLogger(logger_name)
        lib_logger.handlers.clear()
        lib_logger.addHandler(handler)
        lib_logger.propagate = False

        if "sqlalchemy" in logger_name:
            lib_logger.setLevel(logging.DEBUG if settings.debug else logging.WARNING)
        else:
            lib_logger.setLevel(logging.WARNING)


def _configure_sentry(settings: Settings) -> None:
    """Initialize Sentry SDK for error tracking and performance monitoring."""
    try:
        import sentry_sdk

        sentry_sdk.init(
            dsn=settings.sentry_dsn,
            environment=settings.app_env,
            release=settings.app_version,
            traces_sample_rate=0.2,
            profiles_sample_rate=0.1,
            send_default_pii=False,
        )
    except ImportError:
        pass


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    """Get a structlog logger instance.

    Args:
        name: Logger name (typically __name__ from the calling module).

    Returns:
        BoundLogger instance with structured logging capabilities.
    """
    return structlog.get_logger(name or __name__)
