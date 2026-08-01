"""Mission management routes.

Security hardening (Phase D12):
- Mutating endpoints require mission:* permissions and are audit-logged.
- Read endpoints require an authenticated user.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.audit.recorder import record_audit_entry
from app.auth.dependencies import get_current_user, require_permission
from app.dependencies import get_db_session

router = APIRouter()


async def _audit_mission(
    action: str,
    current_user,
    mission_id: str | None = None,
    status: str = "success",
    details: str | None = None,
) -> None:
    """Write a mission action to the compliance audit trail."""
    try:
        await record_audit_entry(
            action=action,
            resource_type="mission",
            resource_id=mission_id,
            actor=str(current_user.id),
            actor_type="user",
            details=details or action,
            status=status,
        )
    except Exception:
        pass


@router.get("")
async def list_missions(
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    return {"message": "List missions"}


@router.post("")
async def create_mission(
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(require_permission("mission:create")),
):
    await _audit_mission("mission.create", current_user)
    return {"message": "Create mission"}


@router.get("/{mission_id}")
async def get_mission(
    mission_id: str,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    return {"message": f"Get mission {mission_id}"}


@router.patch("/{mission_id}")
async def update_mission(
    mission_id: str,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(require_permission("mission:update")),
):
    await _audit_mission("mission.update", current_user, mission_id=mission_id)
    return {"message": f"Update mission {mission_id}"}


@router.post("/{mission_id}/start")
async def start_mission(
    mission_id: str,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(require_permission("mission:start")),
):
    await _audit_mission("mission.start", current_user, mission_id=mission_id)
    return {"message": f"Start mission {mission_id}"}


@router.post("/{mission_id}/cancel")
async def cancel_mission(
    mission_id: str,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(require_permission("mission:cancel")),
):
    await _audit_mission("mission.cancel", current_user, mission_id=mission_id)
    return {"message": f"Cancel mission {mission_id}"}


@router.get("/{mission_id}/inspections")
async def get_mission_inspections(
    mission_id: str,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    return {"message": f"Mission {mission_id} inspections"}
