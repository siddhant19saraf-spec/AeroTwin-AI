"""FastAPI middleware for cross-cutting concerns."""

from app.middleware.cors import configure_cors
from app.middleware.logging import LoggingMiddleware
