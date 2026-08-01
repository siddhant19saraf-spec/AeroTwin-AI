"""Admin authentication routes — user management, role assignment, audit."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.audit.recorder import record_audit_entry
from app.auth.dependencies import require_permission
from app.dependencies import get_db_session
from app.exceptions import NotFoundException, ValidationException
from app.repositories.user_repo import UserRepository
from app.schemas.common import SuccessResponse
from app.security.enums import SecurityEventType
from app.security.models import SecurityEvent
from app.security.monitoring import get_security_monitor

router = APIRouter()


@router.get("/users", response_model=list[dict])
async def admin_list_users(
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(require_permission("user:read")),
):
    """List all users (admin only)."""
    repo = UserRepository(db)
    users, total = await repo.list(limit=1000)
    return [
        {
            "id": str(u.id),
            "email": u.email,
            "display_name": u.display_name,
            "role": u.role,
            "region": u.region,
            "is_active": u.is_active,
            "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
            "mfa_enabled": getattr(u, "mfa_enabled", False),
            "is_email_verified": getattr(u, "is_email_verified", False),
        }
        for u in users
    ]


@router.put("/users/{user_id}/role", response_model=SuccessResponse)
async def admin_set_user_role(
    user_id: str,
    body: dict,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(require_permission("user:manage_roles")),
):
    """Change a user's role (admin only)."""
    from uuid import UUID

    role = body.get("role")
    if not role:
        raise ValidationException("Role is required")

    from app.security.enums import Role
    if role not in [r.value for r in Role]:
        raise ValidationException(f"Invalid role: {role}")

    repo = UserRepository(db)
    user = await repo.get(UUID(user_id))
    if user is None:
        raise NotFoundException("User", user_id)

    old_role = user.role
    user.role = role

    monitor = get_security_monitor()
    await monitor.record_event(SecurityEvent(
        event_type=SecurityEventType.ROLE_CHANGED,
        severity="info",
        actor=str(current_user.id),
        actor_type="user",
        resource="user",
        resource_id=user_id,
        details={"old_role": old_role, "new_role": role},
    ))
    await record_audit_entry(
        action="user.role.changed",
        resource_type="user",
        resource_id=user_id,
        actor=str(current_user.id),
        actor_type="user",
        details=f"Role changed from '{old_role}' to '{role}'",
        input_data={"old_role": old_role, "new_role": role},
        status="success",
    )

    return SuccessResponse(
        message=f"User role changed from '{old_role}' to '{role}'"
    )


@router.post("/users/{user_id}/deactivate", response_model=SuccessResponse)
async def admin_deactivate_user(
    user_id: str,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(require_permission("user:update")),
):
    """Deactivate a user account (admin only)."""
    from uuid import UUID

    repo = UserRepository(db)
    user = await repo.get(UUID(user_id))
    if user is None:
        raise NotFoundException("User", user_id)

    if not user.is_active:
        raise ValidationException("User is already deactivated")

    user.is_active = False

    monitor = get_security_monitor()
    await monitor.record_event(SecurityEvent(
        event_type=SecurityEventType.USER_DEACTIVATED,
        severity="warning",
        actor=str(current_user.id),
        actor_type="user",
        resource="user",
        resource_id=user_id,
        details={"reason": "admin deactivation"},
    ))
    await record_audit_entry(
        action="user.deactivated",
        resource_type="user",
        resource_id=user_id,
        actor=str(current_user.id),
        actor_type="user",
        details=f"User '{user_id}' deactivated",
        status="success",
    )

    return SuccessResponse(message=f"User '{user_id}' deactivated")


@router.post("/users/{user_id}/activate", response_model=SuccessResponse)
async def admin_activate_user(
    user_id: str,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(require_permission("user:update")),
):
    """Activate a user account (admin only)."""
    from uuid import UUID

    repo = UserRepository(db)
    user = await repo.get(UUID(user_id))
    if user is None:
        raise NotFoundException("User", user_id)

    if user.is_active:
        raise ValidationException("User is already active")

    user.is_active = True

    monitor = get_security_monitor()
    await monitor.record_event(SecurityEvent(
        event_type=SecurityEventType.USER_ACTIVATED,
        severity="info",
        actor=str(current_user.id),
        actor_type="user",
        resource="user",
        resource_id=user_id,
        details={"reason": "admin activation"},
    ))
    await record_audit_entry(
        action="user.activated",
        resource_type="user",
        resource_id=user_id,
        actor=str(current_user.id),
        actor_type="user",
        details=f"User '{user_id}' activated",
        status="success",
    )

    return SuccessResponse(message=f"User '{user_id}' activated")
