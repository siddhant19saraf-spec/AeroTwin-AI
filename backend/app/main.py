"""
AeroTwin AI — FastAPI Application Entry Point

Initializes the FastAPI application using a factory pattern. Configures
middleware stack, registers all routers, sets up lifespan event handlers
for startup/shutdown, and provides health/version endpoints.

Design decisions:
- Factory function (create_application) enables testability with isolated app instances.
- Structured lifespan context manager ensures clean resource acquisition/release.
- Middleware order: CORSMiddleware (outermost) → Timing → Logging → Auth (innermost).
- Version endpoint included for CI/CD deployment verification.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import asyncio
import structlog
from fastapi import FastAPI

from app.api.v1.router import api_v1_router
from app.audit import get_audit_recorder
from app.camera.camera_service import get_camera_service
from app.camera.media_service import get_media_service
from app.config import get_settings
from app.database import (
    async_session_factory,
    create_engine_pool,
    dispose_engine,
    verify_database_connection,
)
from app.drone.manager import get_drone_manager
from app.drone.telemetry import get_telemetry_streamer
from app.events import get_event_bus, register_all_handlers
from app.exceptions import (
    AppException,
    ConflictException,
    ForbiddenException,
    NotFoundException,
    UnauthorizedException,
    ValidationException,
    app_exception_handler,
    generic_exception_handler,
    validation_exception_handler,
)
from app.logging_config import setup_logging
from app.metrics import get_metrics_collector
from app.middleware.auth import AuthenticationMiddleware
from app.middleware.logging import LoggingMiddleware
from app.middleware.timing import TimingMiddleware
from app.notifications import get_notification_manager
from app.observability import (
    TraceMiddleware,
    get_health_registry,
)
from app.observability.prometheus import (
    PrometheusMiddleware,
    prometheus_metrics_endpoint,
)
from app.orchestration import get_workflow_orchestrator
from app.realtime import get_sse_manager, get_ws_manager
from app.reliability import (
    ShutdownPhase,
    get_shutdown_handler,
)
from app.vision.models.enums import DefectType
from app.vision.queue.queue_manager import get_queue_manager
from app.vision.registry.model_registry import get_model_registry

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Application lifespan: startup initialization and shutdown cleanup.

    Startup:
    - Load configuration from environment.
    - Configure structured logging with structlog.
    - Create database connection pool.
    - Verify database connectivity.
    - Initialize Phase 10 subsystems (event bus, audit, metrics, notifications, realtime, orchestration).

    Shutdown:
    - Gracefully dispose of the database connection pool.
    """
    settings = get_settings()
    setup_logging(settings)
    create_engine_pool(settings)
    await verify_database_connection()

    # Initialize Phase 10 subsystems
    event_bus = get_event_bus()
    register_all_handlers()
    get_audit_recorder()
    get_metrics_collector()
    # Realtime consumers run as background tasks; awaiting them would block startup forever.
    asyncio.create_task(get_notification_manager().listen_to_event_bus())
    asyncio.create_task(get_ws_manager().listen_to_event_bus())
    asyncio.create_task(get_sse_manager().listen_to_event_bus())
    get_workflow_orchestrator()

    # Phase D14: observability stack (tracing, log capture, persistence)
    from app.database import get_engine
    from app.observability.alerts import get_alert_engine
    from app.observability.config import get_ops_settings
    from app.observability.logs import get_log_store
    from app.observability.persistence import configure_session_factory
    from app.observability.tracing import (
        attach_query_tracing,
        setup_tracing,
        start_background_flusher,
        stop_background_flusher,
    )

    ops_settings = get_ops_settings()
    setup_tracing(service_name=ops_settings.service_name)
    configure_session_factory(async_session_factory)
    attach_query_tracing(get_engine())
    trace_flusher = start_background_flusher(ops_settings.trace_flush_interval_seconds)
    await get_log_store().start_worker(ops_settings.log_queue_poll_seconds)
    get_alert_engine()
    logger.info("observability_stack_initialized", service=ops_settings.service_name)

    # Register health checks
    registry = get_health_registry()
    registry.register("database", verify_database_connection, timeout=5.0)
    registry.register("event_bus", lambda: event_bus is not None)
    registry.register("orchestrator", lambda: get_workflow_orchestrator() is not None)
    registry.register("realtime", lambda: get_ws_manager() is not None)
    registry.register("camera", lambda: get_camera_service() is not None)
    registry.register("media", lambda: get_media_service() is not None)
    registry.register("vision_queue", lambda: get_queue_manager() is not None)
    registry.register("model_registry", lambda: get_model_registry() is not None)
    registry.register("telemetry", lambda: get_telemetry_streamer() is not None)
    registry.register("notifications", lambda: get_notification_manager() is not None)
    registry.register("audit", lambda: get_audit_recorder() is not None)
    registry.register("metrics", lambda: get_metrics_collector() is not None)
    registry.register("alert_engine", lambda: get_alert_engine() is not None)
    registry.register("log_store", lambda: get_log_store() is not None)

    # Initialize drone subsystem
    try:
        drone_manager = get_drone_manager()
        await drone_manager.initialize()
        await get_telemetry_streamer().start()
        registry.register("drone_manager", lambda: drone_manager.is_connected, timeout=5.0)
        logger.info("drone_subsystem_initialized")
    except Exception as e:
        logger.warning("drone_subsystem_init_failed", error=str(e))

    # Initialize camera & media pipeline
    try:
        camera_svc = get_camera_service()
        await camera_svc.initialize()
        await get_media_service().initialize()
        registry.register("camera_service", lambda: camera_svc.get_camera("default") is not None, timeout=5.0)
        logger.info("camera_subsystem_initialized")
    except Exception as e:
        logger.warning("camera_subsystem_init_failed", error=str(e))

    # Initialize vision inspection engine
    try:
        await get_queue_manager().start()
        model_registry = get_model_registry()
        model_registry.register(
            name="yolo",
            version="1.0.0",
            framework="ultralytics",
            input_size=(640, 640),
            supported_defects=[d.value for d in DefectType],
        )
        registry.register("vision_engine", lambda: True, timeout=5.0)
        logger.info("vision_subsystem_initialized")
    except Exception as e:
        logger.warning("vision_subsystem_init_failed", error=str(e))

    # Register shutdown handlers
    shutdown = get_shutdown_handler()
    shutdown.register(ShutdownPhase.FLUSH_BUFFERS, dispose_engine)

    yield

    try:
        await drone_manager.disconnect_all()
    except Exception:
        pass
    try:
        await get_camera_service().shutdown()
        await get_media_service().shutdown()
        await get_queue_manager().stop()
    except Exception:
        pass

    # Phase D14: stop observability workers (flush before engine dispose)
    stop_background_flusher()
    try:
        await get_log_store().stop_worker()
    except Exception:
        pass
    await shutdown.shutdown()


def create_application() -> FastAPI:
    """Factory function that creates and fully configures the FastAPI application.

    Returns:
        Fully configured FastAPI instance with middleware, exception handlers,
        and route registrations.
    """
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="The Autonomous Infrastructure Intelligence Platform",
        docs_url="/docs" if settings.debug else None,
        redoc_url="/redoc" if settings.debug else None,
        lifespan=lifespan,
        redirect_slashes=True,
        terms_of_service="https://aerotwin.ai/terms",
        contact={
            "name": "AeroTwin AI Engineering",
            "url": "https://aerotwin.ai/support",
        },
        license_info={
            "name": "Proprietary",
            "url": "https://aerotwin.ai/license",
        },
    )

    _register_middleware(app, settings)
    _register_exception_handlers(app)
    _register_routes(app)

    return app


def _register_middleware(app: FastAPI, settings) -> None:
    """Register middleware in order of execution (outermost first).

    Order matters: CORSMiddleware must be outermost for preflight handling.
    """
    from fastapi.middleware.cors import CORSMiddleware as FastAPICORSMiddleware

    app.add_middleware(
        FastAPICORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=[
            "Authorization",
            "Content-Type",
            "X-Request-ID",
            "X-API-Key",
        ],
        expose_headers=["X-Request-ID"],
        max_age=600,
    )
    app.add_middleware(TraceMiddleware)
    app.add_middleware(PrometheusMiddleware)
    app.add_middleware(TimingMiddleware)
    app.add_middleware(LoggingMiddleware)
    app.add_middleware(AuthenticationMiddleware)
    from app.security.headers import DEFAULT_CSP, SecurityHeadersMiddleware

    app.add_middleware(
        SecurityHeadersMiddleware,
        content_security_policy=DEFAULT_CSP,
    )


def _register_exception_handlers(app: FastAPI) -> None:
    """Register global exception handlers for structured error responses.

    Handles both custom AppException subclasses and unexpected errors.
    """
    app.add_exception_handler(AppException, app_exception_handler)
    app.add_exception_handler(ValidationException, validation_exception_handler)
    app.add_exception_handler(NotFoundException, app_exception_handler)
    app.add_exception_handler(ForbiddenException, app_exception_handler)
    app.add_exception_handler(UnauthorizedException, app_exception_handler)
    app.add_exception_handler(ConflictException, app_exception_handler)
    app.add_exception_handler(Exception, generic_exception_handler)


def _register_routes(app: FastAPI) -> None:
    """Register all API routers under versioned prefixes.

    `api_v1_router` (app/api/v1/router.py) is the single aggregation point;
    orchestration, realtime, and metrics routers are included there with
    their own prefixes and must not be re-registered here (duplicate and
    nested `/api/v1/api/v1/*` paths).
    """
    app.include_router(api_v1_router, prefix="/api/v1")

    app.get("/metrics", include_in_schema=False)(prometheus_metrics_endpoint)


app = create_application()
