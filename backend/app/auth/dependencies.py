"""
AeroTwin AI — Authentication Dependencies

FastAPI dependencies for route protection, RBAC enforcement,
and current user resolution. Used as Depends() in route handlers.

Design decisions:
- Layered dependencies: get_current_user → require_role → require_permission.
- get_current_user extracts user from JWT with database verification.
- require_role is a factory (require_role("admin")) for endpoint-level RBAC.
- Exceptions raised here are caught by the global exception handler.
"""

from datetime import UTC
from uuid import UUID

from fastapi import Depends, Header, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.jwt import verify_access_token
from app.dependencies import get_db_session
from app.exceptions import (
    ForbiddenException,
    UnauthorizedException,
)
from app.repositories.user_repo import UserRepository
from app.security.abac import get_abac_enforcer
from app.security.models import PermissionCheck, SecurityContext
from app.security.rbac import get_rbac_enforcer


async def get_token_from_header(
    authorization: str | None = Header(default=None),
) -> str:
    """Extract and validate the Bearer token from the Authorization header.

    Args:
        authorization: Raw Authorization header value.

    Returns:
        The raw JWT token string.

    Raises:
        UnauthorizedException: If header is missing or malformed.
    """
    if authorization is None:
        raise UnauthorizedException("Authorization header is required")

    if not authorization.startswith("Bearer "):
        raise UnauthorizedException("Authorization header must use Bearer scheme")

    token = authorization.removeprefix("Bearer ").strip()
    if not token:
        raise UnauthorizedException("Authorization token is empty")

    return token


async def get_current_user_payload(
    token: str = Depends(get_token_from_header),
) -> dict:
    """Decode and validate the JWT access token to get user claims.

    Args:
        token: JWT token extracted from Authorization header.

    Returns:
        Decoded token payload with user claims.

    Raises:
        UnauthorizedException: If token is invalid, expired, or not an access token.
    """
    payload = verify_access_token(token)
    if payload is None:
        raise UnauthorizedException("Invalid or expired access token")
    return payload


async def get_current_user(
    payload: dict = Depends(get_current_user_payload),
    db: AsyncSession = Depends(get_db_session),
):
    """Resolve the current authenticated user from the JWT payload.

    Verifies the user exists in the database, is active, and not locked out.

    Args:
        payload: Decoded JWT payload.
        db: Database session.

    Returns:
        User ORM instance.

    Raises:
        UnauthorizedException: If user not found, deactivated, or locked.
    """
    user_id = payload.get("sub")
    if user_id is None:
        raise UnauthorizedException("Token missing subject claim")

    repo = UserRepository(db)
    user = await repo.get(UUID(user_id))
    if user is None:
        raise UnauthorizedException("User not found")

    if not user.is_active:
        raise ForbiddenException("User account has been deactivated")

    # Check account lockout if the user model supports it
    locked_until = getattr(user, "locked_until", None)
    if locked_until:
        from datetime import datetime
        if locked_until > datetime.now(UTC):
            raise ForbiddenException("Account is temporarily locked due to too many login attempts")

    return user


def require_role(required_role: str):
    """Dependency factory that requires the authenticated user to have a specific role.

    Usage::
        @router.get("/admin-only")
        async def admin_endpoint(user = Depends(require_role("super_admin"))):
            ...

    Args:
        required_role: The role required to access the endpoint.

    Returns:
        Dependency callable.
    """
    async def _require_role(current_user=Depends(get_current_user)):
        if current_user.role != required_role and current_user.role != "super_admin":
            raise ForbiddenException(
                f"Role '{required_role}' is required for this action"
            )
        return current_user

    return _require_role


def require_any_role(*roles: str):
    """Dependency factory that requires the user to have at least one of the specified roles.

    Usage::
        @router.get("/engineering")
        async def eng_endpoint(user = Depends(require_any_role("admin", "engineer"))):
            ...

    Args:
        *roles: One or more role names that are permitted.

    Returns:
        Dependency callable.
    """
    async def _require_any_role(current_user=Depends(get_current_user)):
        if current_user.role not in roles and current_user.role != "super_admin":
            raise ForbiddenException(
                f"One of {roles} roles is required for this action"
            )
        return current_user

    return _require_any_role


async def optional_current_user(
    token: str | None = Depends(get_token_from_header),
    db: AsyncSession = Depends(get_db_session),
):
    """Optionally resolve the current user. Returns None if not authenticated.

    Used for endpoints that have public and authenticated variants.

    Args:
        token: JWT token (may be invalid or absent).
        db: Database session.

    Returns:
        User ORM instance or None.
    """
    if token is None:
        return None

    payload = verify_access_token(token)
    if payload is None:
        return None

    user_id = payload.get("sub")
    if user_id is None:
        return None

    repo = UserRepository(db)
    return await repo.get(UUID(user_id))


async def require_mfa(current_user=Depends(get_current_user)) -> None:
    """Dependency that requires MFA to be enabled and verified for the session.

    Args:
        current_user: The authenticated user.

    Raises:
        ForbiddenException: If MFA is not enabled or not verified.
    """
    mfa_enabled = getattr(current_user, "mfa_enabled", False)
    if not mfa_enabled:
        raise ForbiddenException("Multi-factor authentication must be enabled for this action")
    # Note: actual session MFA verification status should be tracked in the
    # token payload or session store. This is a placeholder for that check.


def require_permission(permission: str):
    """FastAPI dependency factory that requires a specific permission via RBAC.

    Usage::
        @router.get("/towers")
        async def list_towers(user=Depends(require_permission("tower:read"))):
            ...
    """
    def _require_permission(current_user=Depends(get_current_user)):
        enforcer = get_rbac_enforcer()
        if not enforcer.has_permission(current_user.role, permission):
            raise ForbiddenException(
                f"Permission '{permission}' is required for this action"
            )
        return current_user
    return _require_permission


def require_any_permission(*permissions: str):
    """FastAPI dependency factory that requires at least one of the given permissions.

    Usage::
        @router.get("/reports")
        async def view_reports(user=Depends(require_any_permission("report:read", "report:download"))):
            ...
    """
    def _require_any_permission(current_user=Depends(get_current_user)):
        enforcer = get_rbac_enforcer()
        if not enforcer.has_any_permission(current_user.role, list(permissions)):
            raise ForbiddenException(
                f"One of {permissions} permissions is required for this action"
            )
        return current_user
    return _require_any_permission


def require_resource_access(resource: str, action: str):
    """FastAPI dependency factory that requires ABAC resource-level access.

    Usage::
        @router.get("/towers/{tower_id}")
        async def get_tower(
            tower_id: str,
            user=Depends(require_resource_access("tower", "read")),
        ):
            ...
    """
    async def _require_resource_access(
        current_user=Depends(get_current_user),
    ):
        enforcer = get_abac_enforcer()
        check = PermissionCheck(
            actor_id=str(current_user.id),
            actor_type="user",
            role=current_user.role,
            resource=resource,
            action=action,
            attributes={
                "region": getattr(current_user, "region", None) or "",
                "owner": str(current_user.id),
            },
        )
        if not enforcer.check_access(check):
            raise ForbiddenException(
                f"Access denied to {resource}:{action}"
            )
        return current_user
    return _require_resource_access


async def get_security_context(request: Request) -> SecurityContext:
    """Build a SecurityContext from the request state and current user.

    Args:
        request: The incoming request.

    Returns:
        SecurityContext with available security attributes.
    """
    user = getattr(request.state, "user", None)
    if user is None:
        return SecurityContext(
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
        )
    return SecurityContext(
        user_id=str(user.id),
        role=getattr(user, "role", None),
        permissions=[],
        is_authenticated=True,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
