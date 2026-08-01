"""
AeroTwin AI — Attribute-Based Access Control

ABAC policy engine that evaluates access decisions based on
subject attributes, resource attributes, and environmental context.
Supports dynamic policy rules with condition evaluation.

Design:
- Policy-based: each policy has conditions that are evaluated
- Attribute sources: user (role, region), resource (type, owner), environment (time, IP)
- Condition language: simple dict-based rules (eq, neq, gt, lt, in, contains)
- Deny rules override allow rules
"""

import re
from datetime import UTC, datetime
from typing import Any

from app.security.enums import Role
from app.security.models import AccessPolicy, PermissionCheck


class ABACEnforcer:
    """Attribute-based access control enforcer with configurable policies."""

    def __init__(self) -> None:
        self._policies: dict[str, AccessPolicy] = {}

    def add_policy(self, policy: AccessPolicy) -> None:
        """Register a policy for evaluation."""
        self._policies[policy.id] = policy

    def remove_policy(self, policy_id: str) -> None:
        """Remove a policy by ID."""
        self._policies.pop(policy_id, None)

    def check_access(self, permission_check: PermissionCheck) -> bool:
        """Evaluate whether access should be granted.

        Args:
            permission_check: The access request details.

        Returns:
            True if access is allowed, False if denied.
        """
        applicable = self.get_applicable_policies(permission_check)

        # Sort by priority (higher = evaluated first)
        applicable.sort(key=lambda p: p.priority, reverse=True)

        # Deny rules override allow rules: evaluate all, deny wins
        allowed = False
        for policy in applicable:
            if not policy.is_active:
                continue
            if not self._evaluate_policy_conditions(policy, permission_check):
                continue
            if policy.effect == "deny":
                return False
            allowed = True

        return allowed

    def get_applicable_policies(self, permission_check: PermissionCheck) -> list[AccessPolicy]:
        """Get policies that apply to the given permission check."""
        applicable: list[AccessPolicy] = []
        for policy in self._policies.values():
            if not policy.is_active:
                continue

            # Check role match (wildcard "*" matches any role)
            if policy.roles:
                if "*" not in policy.roles and permission_check.role not in policy.roles:
                    continue

            # Check permission match
            action_perm = f"{permission_check.resource}:{permission_check.action}"
            if policy.permissions and action_perm not in policy.permissions:
                continue

            # Check resource pattern match
            if policy.resources:
                matched = False
                for resource_pattern in policy.resources:
                    if self._match_resource(resource_pattern, permission_check.resource):
                        matched = True
                        break
                if not matched:
                    continue

            applicable.append(policy)

        return applicable

    def _evaluate_policy_conditions(self, policy: AccessPolicy,
                                     permission_check: PermissionCheck) -> bool:
        """Evaluate all conditions in a policy."""
        if not policy.conditions:
            return True

        # Build attribute dictionary
        attributes = {
            "user": {
                "id": permission_check.actor_id,
                "type": permission_check.actor_type,
                "role": permission_check.role or "",
                "region": permission_check.attributes.get("region", ""),
                "department": permission_check.attributes.get("department", ""),
                "organization": permission_check.attributes.get("organization", ""),
                "team": permission_check.attributes.get("team", ""),
            },
            "resource": {
                "type": permission_check.resource,
                "id": permission_check.resource_id or "",
                "owner": permission_check.attributes.get("owner", ""),
                "region": permission_check.attributes.get("resource_region", ""),
                "classification": permission_check.attributes.get("classification", ""),
                "status": permission_check.attributes.get("status", ""),
                "organization": permission_check.attributes.get("resource_organization", ""),
            },
            "environment": {
                "time": datetime.now(UTC).isoformat(),
                "ip_address": permission_check.context.get("ip_address", ""),
                "user_agent": permission_check.context.get("user_agent", ""),
                "is_mfa_verified": permission_check.context.get("mfa_verified", False),
            },
            "context": permission_check.context,
        }

        return self.evaluate_condition(policy.conditions, attributes)

    def evaluate_condition(self, condition: dict, attributes: dict) -> bool:
        """Evaluate a condition dict against attribute values.

        Supported operators: eq, neq, gt, gte, lt, lte, in, not_in,
        contains, and, or, not, match (regex).
        """
        if not isinstance(condition, dict):
            return bool(condition)

        # Logical operators
        if "and" in condition:
            return all(
                self.evaluate_condition(c, attributes) for c in condition["and"]
            )

        if "or" in condition:
            return any(
                self.evaluate_condition(c, attributes) for c in condition["or"]
            )

        if "not" in condition:
            return not self.evaluate_condition(condition["not"], attributes)

        # Comparison operators — find the first one present
        for operator in ("eq", "neq", "gt", "gte", "lt", "lte", "in", "not_in",
                         "contains", "match"):
            if operator in condition:
                return self._evaluate_comparison(
                    operator, condition[operator], attributes
                )

        return True

    def _evaluate_comparison(self, operator: str, operand: Any,
                              attributes: dict) -> bool:
        """Evaluate a single comparison operation."""
        if not isinstance(operand, dict):
            return True

        for attr_path, expected in operand.items():
            actual = self._resolve_attr_path(attributes, attr_path)

            # If expected value looks like a resource path, resolve it too
            if isinstance(expected, str) and "." in expected:
                resolved = self._resolve_attr_path(attributes, expected)
                if resolved is not None:
                    expected = resolved

            if operator == "eq":
                if actual != expected:
                    return False
            elif operator == "neq":
                if actual == expected:
                    return False
            elif operator == "gt":
                if not (actual is not None and actual > expected):
                    return False
            elif operator == "gte":
                if not (actual is not None and actual >= expected):
                    return False
            elif operator == "lt":
                if not (actual is not None and actual < expected):
                    return False
            elif operator == "lte":
                if not (actual is not None and actual <= expected):
                    return False
            elif operator == "in":
                if actual not in expected:
                    return False
            elif operator == "not_in":
                if actual in expected:
                    return False
            elif operator == "contains":
                if expected not in (actual or ""):
                    return False
            elif operator == "match":
                if actual is None or not re.search(str(expected), str(actual)):
                    return False

        return True

    def _resolve_attr_path(self, attributes: dict, path: str) -> Any:
        """Resolve a dotted attribute path like 'user.region'."""
        parts = path.split(".")
        current = attributes
        for part in parts:
            if isinstance(current, dict):
                current = current.get(part)
            else:
                return None
        return current

    def _match_resource(self, pattern: str, resource: str) -> bool:
        """Match a resource pattern (supports wildcard *)."""
        if pattern == "*":
            return True
        regex = re.escape(pattern).replace(r"\*", ".*")
        return bool(re.match(f"^{regex}$", resource))


_abac_enforcer: ABACEnforcer | None = None


def get_abac_enforcer() -> ABACEnforcer:
    """Return the singleton ABACEnforcer instance with default policies."""
    global _abac_enforcer
    if _abac_enforcer is None:
        _abac_enforcer = ABACEnforcer()
        _abac_enforcer.add_policy(AccessPolicy(
            name="admin_access",
            description="Admins can access everything",
            effect="allow",
            roles=[Role.SUPER_ADMIN.value, Role.ADMIN.value],
            resources=["*"],
            permissions=[],
            conditions={},
            priority=100,
        ))
        _abac_enforcer.add_policy(AccessPolicy(
            name="region_restricted",
            description="Field engineers and inspectors restricted to their region",
            effect="allow",
            roles=[Role.FIELD_ENGINEER.value, Role.INSPECTOR.value],
            resources=["tower", "inspection", "defect"],
            conditions={
                "eq": {
                    "user.region": "{resource.region}"
                }
            },
            priority=50,
        ))
        _abac_enforcer.add_policy(AccessPolicy(
            name="org_isolation",
            description="Deny cross-organization resource access (tenant isolation)",
            effect="deny",
            roles=[],
            resources=["*"],
            conditions={
                "and": [
                    {"neq": {"user.organization": ""}},
                    {"neq": {"resource.organization": ""}},
                    {"neq": {"user.organization": "resource.organization"}},
                ]
            },
            priority=200,
        ))
        _abac_enforcer.add_policy(AccessPolicy(
            name="owner_access",
            description="Users can access resources they created",
            effect="allow",
            roles=[],
            resources=["*"],
            conditions={
                "eq": {
                    "user.id": "resource.owner"
                }
            },
            priority=40,
        ))
    return _abac_enforcer
