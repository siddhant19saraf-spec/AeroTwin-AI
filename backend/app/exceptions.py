"""
AeroTwin AI — Exception Hierarchy and Global Handlers

Provides a structured exception hierarchy and FastAPI exception handlers
that return consistent JSON error responses across the entire API surface.

Design:
- Base AppException with status_code, error code, and detail fields.
- Specialized subclasses for common HTTP errors (404, 401, 403, 400, 409, 429).
- Global handler for unhandled exceptions returns a safe generic message.
- Handler for Pydantic ValidationError returns field-level error details.
- All responses include the request correlation ID for debugging.
"""

import logging

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


class AppException(Exception):
    """Base application exception with structured error information.

    All custom exceptions should inherit from this class.
    """

    def __init__(
        self,
        status_code: int = 500,
        code: str = "INTERNAL_ERROR",
        detail: str = "An unexpected error occurred.",
        request_id: str | None = None,
    ) -> None:
        self.status_code = status_code
        self.code = code
        self.detail = detail
        self.request_id = request_id
        super().__init__(self.detail)


class NotFoundException(AppException):
    """Raised when a requested resource does not exist."""

    def __init__(self, resource: str = "Resource", resource_id: str | None = None) -> None:
        detail = f"{resource} not found"
        if resource_id:
            detail = f"{resource} with id '{resource_id}' not found"
        super().__init__(status_code=404, code="NOT_FOUND", detail=detail)


class ForbiddenException(AppException):
    """Raised when the user lacks permission for the requested action."""

    def __init__(self, detail: str = "Insufficient permissions") -> None:
        super().__init__(status_code=403, code="FORBIDDEN", detail=detail)


class UnauthorizedException(AppException):
    """Raised when authentication is required or credentials are invalid."""

    def __init__(self, detail: str = "Invalid or expired authentication credentials") -> None:
        super().__init__(status_code=401, code="UNAUTHORIZED", detail=detail)


class ValidationException(AppException):
    """Raised when request data fails business rule validation."""

    def __init__(self, detail: str = "Validation failed", errors: list[dict] | None = None) -> None:
        self.errors = errors or []
        super().__init__(status_code=400, code="VALIDATION_ERROR", detail=detail)


class ConflictException(AppException):
    """Raised when the request conflicts with the current resource state."""

    def __init__(self, detail: str = "Resource conflict") -> None:
        super().__init__(status_code=409, code="CONFLICT", detail=detail)


class RateLimitException(AppException):
    """Raised when the request exceeds the rate limit."""

    def __init__(self, detail: str = "Too many requests. Please try again later.") -> None:
        super().__init__(status_code=429, code="RATE_LIMITED", detail=detail)


class ServiceUnavailableException(AppException):
    """Raised when an external service dependency is unavailable."""

    def __init__(self, detail: str = "Service temporarily unavailable") -> None:
        super().__init__(status_code=503, code="SERVICE_UNAVAILABLE", detail=detail)


# ── Exception Handlers ──────────────────────────────────────────


def _build_error_response(
    request: Request,
    status_code: int,
    code: str,
    message: str,
    errors: list[dict] | None = None,
) -> JSONResponse:
    """Build a consistent error response JSON body."""
    body: dict = {
        "error": code,
        "message": message,
        "request_id": getattr(request.state, "request_id", None),
    }
    if errors:
        body["errors"] = errors
    return JSONResponse(status_code=status_code, content=body)


async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    """Global handler for all AppException subclasses."""
    return _build_error_response(
        request=request,
        status_code=exc.status_code,
        code=exc.code,
        message=exc.detail,
        errors=getattr(exc, "errors", None),
    )


async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Handler for Pydantic request validation errors.

    Returns field-level error details for debugging.
    """
    errors = []
    for error in exc.errors():
        errors.append({
            "field": ".".join(str(loc) for loc in error["loc"]),
            "message": error["msg"],
            "type": error["type"],
        })

    return _build_error_response(
        request=request,
        status_code=422,
        code="VALIDATION_ERROR",
        message="Request validation failed",
        errors=errors,
    )


async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Catch-all handler for unhandled exceptions.

    Logs the full traceback server-side but returns a sanitized
    message to the client to avoid information leakage.
    """
    logger.exception(
        "Unhandled exception",
        extra={
            "path": request.url.path,
            "method": request.method,
            "error": str(exc),
        },
    )

    return _build_error_response(
        request=request,
        status_code=500,
        code="INTERNAL_ERROR",
        message="An unexpected error occurred. Please try again later.",
    )
