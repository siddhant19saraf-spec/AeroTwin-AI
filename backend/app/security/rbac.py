"""
AeroTwin AI — Role-Based Access Control

Enterprise RBAC system with role-permission mapping, hierarchical
role inheritance, and FastAPI dependency integration.

Role Hierarchy:
  super_admin > admin > operations_manager > field_engineer > inspector > viewer
  executive (parallel branch - read-only)
  auditor (parallel branch - read-only, audit/compliance focused)

Permission Matrix:
  Each role has a defined set of permissions.
  super_admin has ALL permissions.
  admin inherits everything except security:manage_roles.
  Each role inherits permissions from roles below it.
"""

from app.exceptions import ForbiddenException
from app.security.enums import Permission, Role

# ── Permission Matrix ─────────────────────────────────────────────────────

ALL_PERMISSIONS = [p.value for p in Permission]

ROLE_PERMISSIONS: dict[str, list[str]] = {
    Role.SUPER_ADMIN.value: ALL_PERMISSIONS,
    Role.ADMIN.value: [
        p for p in ALL_PERMISSIONS
        if p != Permission.SECURITY_MANAGE_ROLES.value
    ],
    Role.OPERATIONS_MANAGER.value: [
        Permission.TOWER_READ.value,
        Permission.TOWER_CREATE.value,
        Permission.TOWER_UPDATE.value,
        Permission.TOWER_DELETE.value,
        Permission.TOWER_LIST.value,
        Permission.MISSION_READ.value,
        Permission.MISSION_CREATE.value,
        Permission.MISSION_UPDATE.value,
        Permission.MISSION_DELETE.value,
        Permission.MISSION_START.value,
        Permission.MISSION_CANCEL.value,
        Permission.DRONE_CONTROL.value,
        Permission.CAMERA_CONTROL.value,
        Permission.INSPECTION_READ.value,
        Permission.INSPECTION_CREATE.value,
        Permission.DEFECT_READ.value,
        Permission.DEFECT_RESOLVE.value,
        Permission.REPORT_READ.value,
        Permission.REPORT_CREATE.value,
        Permission.REPORT_DOWNLOAD.value,
        Permission.WORKFLOW_READ.value,
        Permission.WORKFLOW_CREATE.value,
        Permission.WORKFLOW_CANCEL.value,
        Permission.AGENT_READ.value,
        Permission.USER_READ.value,
        Permission.SYSTEM_READ.value,
        Permission.SYSTEM_METRICS.value,
        Permission.AUDIT_READ.value,
        Permission.NOTIFICATION_READ.value,
        Permission.NOTIFICATION_SEND.value,
        Permission.MAINTENANCE_READ.value,
        Permission.MAINTENANCE_CREATE.value,
        Permission.MAINTENANCE_SCHEDULE.value,
        Permission.ML_MODEL_READ.value,
        Permission.ML_MODEL_WRITE.value,
        Permission.ML_MODEL_DEPLOY.value,
        Permission.ML_DATASET_READ.value,
        Permission.ML_DATASET_WRITE.value,
        Permission.ML_TRAINING_READ.value,
        Permission.ML_TRAINING_RUN.value,
        Permission.ML_EVAL_READ.value,
        Permission.ML_EVAL_RUN.value,
        Permission.ML_METRICS_READ.value,
        Permission.ML_FEEDBACK_READ.value,
        Permission.ML_FEEDBACK_WRITE.value,
        Permission.OBS_DASHBOARD_READ.value,
        Permission.OBS_METRICS_READ.value,
        Permission.OBS_LOGS_READ.value,
        Permission.OBS_ALERTS_READ.value,
        Permission.OBS_ALERTS_WRITE.value,
        Permission.OBS_TRACING_READ.value,
        Permission.OBS_RELIABILITY_READ.value,
    ],
    Role.FIELD_ENGINEER.value: [
        Permission.TOWER_READ.value,
        Permission.TOWER_LIST.value,
        Permission.MISSION_READ.value,
        Permission.INSPECTION_READ.value,
        Permission.INSPECTION_CREATE.value,
        Permission.INSPECTION_UPDATE.value,
        Permission.DEFECT_READ.value,
        Permission.DEFECT_CREATE.value,
        Permission.DEFECT_UPDATE.value,
        Permission.DEFECT_RESOLVE.value,
        Permission.TWIN_READ.value,
        Permission.PREDICT_READ.value,
        Permission.REPORT_READ.value,
        Permission.REPORT_DOWNLOAD.value,
        Permission.NOTIFICATION_READ.value,
        Permission.MAINTENANCE_READ.value,
        Permission.ML_MODEL_READ.value,
        Permission.ML_FEEDBACK_READ.value,
        Permission.ML_FEEDBACK_WRITE.value,
    ],
    Role.INSPECTOR.value: [
        Permission.TOWER_READ.value,
        Permission.TOWER_LIST.value,
        Permission.INSPECTION_READ.value,
        Permission.INSPECTION_CREATE.value,
        Permission.INSPECTION_UPDATE.value,
        Permission.DEFECT_READ.value,
        Permission.DEFECT_CREATE.value,
        Permission.DEFECT_UPDATE.value,
        Permission.TWIN_READ.value,
        Permission.REPORT_READ.value,
        Permission.NOTIFICATION_READ.value,
    ],
    Role.EXECUTIVE.value: [
        Permission.TOWER_READ.value,
        Permission.TOWER_LIST.value,
        Permission.MISSION_READ.value,
        Permission.INSPECTION_READ.value,
        Permission.DEFECT_READ.value,
        Permission.TWIN_READ.value,
        Permission.PREDICT_READ.value,
        Permission.REPORT_READ.value,
        Permission.REPORT_DOWNLOAD.value,
        Permission.USER_READ.value,
        Permission.SYSTEM_READ.value,
        Permission.SYSTEM_METRICS.value,
        Permission.AUDIT_READ.value,
        Permission.SECURITY_READ.value,
        Permission.WORKFLOW_READ.value,
        Permission.AGENT_READ.value,
        Permission.NOTIFICATION_READ.value,
        Permission.MAINTENANCE_READ.value,
        Permission.ML_MODEL_READ.value,
        Permission.ML_DATASET_READ.value,
        Permission.ML_TRAINING_READ.value,
        Permission.ML_EVAL_READ.value,
        Permission.ML_METRICS_READ.value,
        Permission.OBS_DASHBOARD_READ.value,
        Permission.OBS_METRICS_READ.value,
        Permission.OBS_LOGS_READ.value,
        Permission.OBS_ALERTS_READ.value,
        Permission.OBS_TRACING_READ.value,
        Permission.OBS_RELIABILITY_READ.value,
    ],
    Role.AUDITOR.value: [
        Permission.AUDIT_READ.value,
        Permission.AUDIT_EXPORT.value,
        Permission.USER_READ.value,
        Permission.SYSTEM_READ.value,
        Permission.SYSTEM_LOGS.value,
        Permission.SYSTEM_METRICS.value,
        Permission.SECURITY_READ.value,
        Permission.WORKFLOW_READ.value,
        Permission.AGENT_READ.value,
        Permission.REPORT_READ.value,
        Permission.REPORT_DOWNLOAD.value,
        Permission.NOTIFICATION_READ.value,
        Permission.OBS_METRICS_READ.value,
        Permission.OBS_LOGS_READ.value,
        Permission.OBS_ALERTS_READ.value,
        Permission.OBS_TRACING_READ.value,
    ],
    Role.VIEWER.value: [
        Permission.TOWER_READ.value,
        Permission.TOWER_LIST.value,
        Permission.MISSION_READ.value,
        Permission.INSPECTION_READ.value,
        Permission.REPORT_READ.value,
    ],
}

ROLE_HIERARCHY: dict[str, list[str]] = {
    Role.SUPER_ADMIN.value: [Role.ADMIN.value, Role.OPERATIONS_MANAGER.value,
                              Role.FIELD_ENGINEER.value, Role.INSPECTOR.value,
                              Role.VIEWER.value],
    Role.ADMIN.value: [Role.OPERATIONS_MANAGER.value, Role.FIELD_ENGINEER.value,
                        Role.INSPECTOR.value, Role.VIEWER.value],
    Role.OPERATIONS_MANAGER.value: [Role.FIELD_ENGINEER.value, Role.INSPECTOR.value,
                                     Role.VIEWER.value],
    Role.FIELD_ENGINEER.value: [Role.INSPECTOR.value, Role.VIEWER.value],
    Role.INSPECTOR.value: [Role.VIEWER.value],
    Role.EXECUTIVE.value: [],  # parallel branch
    Role.AUDITOR.value: [],  # parallel branch
    Role.VIEWER.value: [],
}


class RBACEnforcer:
    """Role-based access control enforcer with hierarchical inheritance."""

    def __init__(self) -> None:
        self._role_permissions = ROLE_PERMISSIONS
        self._role_hierarchy = ROLE_HIERARCHY

    def has_permission(self, role: str, permission: str) -> bool:
        """Check if a role (or any higher role) has the given permission."""
        return permission in self.get_role_permissions(role)

    def has_any_permission(self, role: str, permissions: list[str]) -> bool:
        """Check if a role has at least one of the given permissions."""
        role_perms = self.get_role_permissions(role)
        return any(p in role_perms for p in permissions)

    def has_all_permissions(self, role: str, permissions: list[str]) -> bool:
        """Check if a role has all of the given permissions."""
        role_perms = self.get_role_permissions(role)
        return all(p in role_perms for p in permissions)

    def get_role_permissions(self, role: str) -> list[str]:
        """Get all permissions for a role, including inherited ones."""
        if role in self._role_permissions and len(self._role_permissions[role]) == len(ALL_PERMISSIONS):
            return ALL_PERMISSIONS  # super_admin

        perms: set[str] = set()

        # Collect from this role
        if role in self._role_permissions:
            perms.update(self._role_permissions[role])

        # Inherit from lower roles
        lower_roles = self.get_lower_roles(role)
        for lower_role in lower_roles:
            if lower_role in self._role_permissions:
                perms.update(self._role_permissions[lower_role])

        return list(perms)

    def get_higher_roles(self, role: str) -> list[str]:
        """Get roles above the current role in the hierarchy."""
        higher = []
        for r, lower in self._role_hierarchy.items():
            if role in lower:
                higher.append(r)
        return higher

    def get_lower_roles(self, role: str) -> list[str]:
        """Get roles below the current role in the hierarchy."""
        return self._role_hierarchy.get(role, []).copy()


_rbac_enforcer: RBACEnforcer | None = None


def get_rbac_enforcer() -> RBACEnforcer:
    """Return the singleton RBACEnforcer instance."""
    global _rbac_enforcer
    if _rbac_enforcer is None:
        _rbac_enforcer = RBACEnforcer()
    return _rbac_enforcer


def require_permission(permission: str):
    """FastAPI dependency factory that requires a specific permission.

    Usage::
        @router.get("/towers")
        async def list_towers(user=Depends(require_permission("tower:read"))):
            ...
    """
    from fastapi import Depends

    from app.auth.dependencies import get_current_user

    def _require_permission(current_user=Depends(get_current_user)):
        enforcer = get_rbac_enforcer()
        if not enforcer.has_permission(current_user.role, permission):
            raise ForbiddenException(
                f"Permission '{permission}' is required for this action"
            )
        return current_user
    return _require_permission
