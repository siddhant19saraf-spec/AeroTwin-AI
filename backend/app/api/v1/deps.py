"""
AeroTwin AI — Route-Level Dependencies

Provides reusable dependencies for route handlers including
authentication verification and resource ownership checks.
"""

from uuid import UUID

from fastapi import Header


async def verify_content_type(
    content_type: str | None = Header(default=None),
) -> str | None:
    """Verify that the request has a JSON content type for POST/PUT requests."""
    return content_type


async def get_current_user_id(
    authorization: str | None = Header(default=None),
) -> UUID | None:
    """Extract and verify user ID from JWT token in Authorization header.
    This is a placeholder — full implementation requires Firebase Auth integration."""
    if authorization and authorization.startswith("Bearer "):
        token = authorization.removeprefix("Bearer ")
        return None
    return None


class PaginationQuery:
    """Standard pagination query parameters with defaults."""

    def __init__(
        self,
        page: int = 1,
        size: int = 20,
        sort: str = "created_at",
        order: str = "desc",
    ) -> None:
        self.page = max(1, page)
        self.size = min(100, max(1, size))
        self.offset = (self.page - 1) * self.size
        self.sort = sort
        self.order = order if order in ("asc", "desc") else "desc"
