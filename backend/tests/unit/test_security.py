"""Tests for the Enterprise Security module."""

import asyncio
import uuid
from datetime import UTC, datetime, timedelta

import pytest

from app.security.abac import ABACEnforcer, get_abac_enforcer
from app.security.config import SecuritySettings, get_security_settings
from app.security.enums import (
    Permission,
    Role,
)
from app.security.input_validator import InputValidator
from app.security.models import AccessPolicy, PermissionCheck, SecurityEvent
from app.security.rbac import ROLE_PERMISSIONS, RBACEnforcer, get_rbac_enforcer
from app.security.token_blacklist import TokenBlacklist, get_token_blacklist

# ── Enum Tests ────────────────────────────────────────────────────────────


class TestRoleEnum:
    def test_all_roles(self):
        expected = {
            "super_admin", "admin", "operations_manager",
            "field_engineer", "inspector", "executive", "auditor", "viewer",
        }
        actual = {r.value for r in Role}
        assert actual == expected

    def test_super_admin_is_super(self):
        assert Role.SUPER_ADMIN == "super_admin"

    def test_str_value(self):
        assert str(Role.VIEWER) == "viewer"


class TestPermissionEnum:
    def test_tower_permissions(self):
        assert Permission.TOWER_READ == "tower:read"
        assert Permission.TOWER_CREATE == "tower:create"
        assert Permission.TOWER_UPDATE == "tower:update"
        assert Permission.TOWER_DELETE == "tower:delete"
        assert Permission.TOWER_LIST == "tower:list"

    def test_mission_permissions(self):
        assert Permission.MISSION_START == "mission:start"
        assert Permission.MISSION_CANCEL == "mission:cancel"

    def test_security_permissions(self):
        assert Permission.SECURITY_MANAGE_KEYS == "security:manage_keys"
        assert Permission.SECURITY_MANAGE_MFA == "security:manage_mfa"

    def test_workflow_permissions(self):
        assert Permission.WORKFLOW_PAUSE == "workflow:pause"

    def test_all_permissions_count(self):
        # Count all defined permissions
        count = len(Permission)
        assert count >= 60, f"Expected at least 60 permissions, got {count}"


# ── Permission Matrix Tests ──────────────────────────────────────────────


class TestPermissionMatrix:
    """Verify every role has a defined permission set."""

    def test_all_roles_have_permissions(self):
        for role in Role:
            assert role.value in ROLE_PERMISSIONS, (
                f"Role {role.value} missing from ROLE_PERMISSIONS"
            )

    def test_super_admin_has_all(self):
        all_perms = [p.value for p in Permission]
        super_perms = ROLE_PERMISSIONS[Role.SUPER_ADMIN.value]
        assert set(super_perms) == set(all_perms)

    def test_admin_has_except_manage_roles(self):
        admin_perms = ROLE_PERMISSIONS[Role.ADMIN.value]
        assert Permission.SECURITY_MANAGE_ROLES.value not in admin_perms
        assert Permission.TOWER_CREATE.value in admin_perms
        assert Permission.USER_MANAGE_ROLES.value in admin_perms

    def test_viewer_has_read_only(self):
        viewer_perms = ROLE_PERMISSIONS[Role.VIEWER.value]
        assert Permission.TOWER_READ.value in viewer_perms
        assert Permission.MISSION_READ.value in viewer_perms
        assert Permission.INSPECTION_READ.value in viewer_perms
        assert Permission.REPORT_READ.value in viewer_perms
        assert Permission.TOWER_CREATE.value not in viewer_perms
        assert Permission.MISSION_CREATE.value not in viewer_perms

    def test_field_engineer_has_defect_resolve(self):
        fe_perms = ROLE_PERMISSIONS[Role.FIELD_ENGINEER.value]
        assert Permission.DEFECT_RESOLVE.value in fe_perms
        assert Permission.MISSION_READ.value in fe_perms
        assert Permission.TWIN_READ.value in fe_perms
        assert Permission.PREDICT_READ.value in fe_perms

    def test_operations_manager_has_workflow(self):
        om_perms = ROLE_PERMISSIONS[Role.OPERATIONS_MANAGER.value]
        assert Permission.WORKFLOW_CREATE.value in om_perms
        assert Permission.WORKFLOW_CANCEL.value in om_perms
        assert Permission.MISSION_START.value in om_perms

    def test_executive_has_read_only_across_categories(self):
        exec_perms = ROLE_PERMISSIONS[Role.EXECUTIVE.value]
        # Should have read across categories
        assert Permission.TOWER_READ.value in exec_perms
        assert Permission.MISSION_READ.value in exec_perms
        assert Permission.DEFECT_READ.value in exec_perms
        assert Permission.REPORT_READ.value in exec_perms
        assert Permission.SYSTEM_READ.value in exec_perms
        assert Permission.AUDIT_READ.value in exec_perms
        assert Permission.SECURITY_READ.value in exec_perms
        # Should NOT have write permissions
        assert Permission.TOWER_CREATE.value not in exec_perms
        assert Permission.MISSION_CREATE.value not in exec_perms


# ── RBACEnforcer Tests ────────────────────────────────────────────────────


class TestRBACEnforcer:
    @pytest.fixture
    def enforcer(self) -> RBACEnforcer:
        return RBACEnforcer()

    def test_has_permission(self, enforcer: RBACEnforcer):
        assert enforcer.has_permission("admin", "tower:read") is True
        assert enforcer.has_permission("viewer", "tower:create") is False

    def test_super_admin_has_all(self, enforcer: RBACEnforcer):
        for p in Permission:
            assert enforcer.has_permission("super_admin", p.value)

    def test_viewer_limited(self, enforcer: RBACEnforcer):
        assert enforcer.has_permission("viewer", "tower:read")
        assert not enforcer.has_permission("viewer", "tower:create")
        assert not enforcer.has_permission("viewer", "mission:create")

    def test_has_any_permission(self, enforcer: RBACEnforcer):
        assert enforcer.has_any_permission("admin", ["tower:read", "nonexistent"])
        assert not enforcer.has_any_permission("viewer", ["tower:create", "mission:create"])

    def test_has_all_permissions(self, enforcer: RBACEnforcer):
        assert enforcer.has_all_permissions("admin", ["tower:read", "tower:list"])
        assert not enforcer.has_all_permissions("viewer", ["tower:read", "tower:create"])

    def test_get_role_permissions(self, enforcer: RBACEnforcer):
        perms = enforcer.get_role_permissions("admin")
        assert "tower:read" in perms
        assert "tower:create" in perms
        assert "tower:delete" in perms

    def test_get_role_permissions_super_admin(self, enforcer: RBACEnforcer):
        perms = enforcer.get_role_permissions("super_admin")
        all_perms = [p.value for p in Permission]
        assert set(perms) == set(all_perms)

    def test_role_inheritance_viewer_to_inspector(self, enforcer: RBACEnforcer):
        # Inspector inherits viewer permissions
        inspector = enforcer.get_role_permissions("inspector")
        viewer = enforcer.get_role_permissions("viewer")
        for p in viewer:
            assert p in inspector, f"Inspector should inherit viewer perm: {p}"

    def test_role_inheritance_field_engineer(self, enforcer: RBACEnforcer):
        # Field engineer should have inspector + field_engineer perms
        fe = enforcer.get_role_permissions("field_engineer")
        inspector = enforcer.get_role_permissions("inspector")
        for p in inspector:
            assert p in fe, f"Field engineer should inherit inspector perm: {p}"

    def test_get_higher_roles(self, enforcer: RBACEnforcer):
        higher = enforcer.get_higher_roles("viewer")
        assert "admin" in higher
        assert "super_admin" in higher

    def test_get_lower_roles(self, enforcer: RBACEnforcer):
        lower = enforcer.get_lower_roles("admin")
        assert "operations_manager" in lower
        assert "field_engineer" in lower
        assert "viewer" in lower

    def test_get_lower_roles_viewer(self, enforcer: RBACEnforcer):
        lower = enforcer.get_lower_roles("viewer")
        assert lower == []

    def test_get_rbac_enforcer_singleton(self):
        e1 = get_rbac_enforcer()
        e2 = get_rbac_enforcer()
        assert e1 is e2


# ── ABACEnforcer Tests ────────────────────────────────────────────────────


class TestABACEnforcer:
    @pytest.fixture
    def enforcer(self) -> ABACEnforcer:
        return ABACEnforcer()

    def test_check_access_no_policies(self, enforcer: ABACEnforcer):
        check = PermissionCheck(
            actor_id="user-1",
            actor_type="user",
            role="viewer",
            resource="tower",
            action="read",
        )
        # No applicable policies = no explicit allow = denied
        assert enforcer.check_access(check) is False

    def test_allow_policy(self, enforcer: ABACEnforcer):
        policy = AccessPolicy(
            name="test_allow",
            effect="allow",
            roles=["admin"],
            permissions=["tower:read"],
            resources=["tower"],
        )
        enforcer.add_policy(policy)

        check = PermissionCheck(
            actor_id="user-1",
            actor_type="user",
            role="admin",
            resource="tower",
            action="read",
        )
        assert enforcer.check_access(check) is True

    def test_deny_overrides_allow(self, enforcer: ABACEnforcer):
        allow_policy = AccessPolicy(
            name="allow_all",
            effect="allow",
            roles=["*"],
            resources=["*"],
            priority=10,
        )
        deny_policy = AccessPolicy(
            name="deny_delete",
            effect="deny",
            roles=["*"],
            permissions=["tower:delete"],
            priority=100,
        )
        enforcer.add_policy(allow_policy)
        enforcer.add_policy(deny_policy)

        delete_check = PermissionCheck(
            actor_id="user-1",
            actor_type="user",
            role="admin",
            resource="tower",
            action="delete",
        )
        read_check = PermissionCheck(
            actor_id="user-1",
            actor_type="user",
            role="admin",
            resource="tower",
            action="read",
        )
        assert enforcer.check_access(delete_check) is False
        assert enforcer.check_access(read_check) is True

    def test_region_restricted_access(self, enforcer: ABACEnforcer):
        policy = AccessPolicy(
            name="region_restrict",
            effect="allow",
            roles=["field_engineer"],
            resources=["tower"],
            conditions={
                "eq": {"user.region": "resource.region"}
            },
        )
        enforcer.add_policy(policy)

        # User in same region
        check_same = PermissionCheck(
            actor_id="user-1",
            actor_type="user",
            role="field_engineer",
            resource="tower",
            action="read",
            attributes={"region": "us-east", "resource_region": "us-east"},
        )
        assert enforcer.check_access(check_same) is True

        # User in different region
        check_diff = PermissionCheck(
            actor_id="user-1",
            actor_type="user",
            role="field_engineer",
            resource="tower",
            action="read",
            attributes={"region": "us-west", "resource_region": "us-east"},
        )
        assert enforcer.check_access(check_diff) is False

    def test_owner_access(self, enforcer: ABACEnforcer):
        policy = AccessPolicy(
            name="owner_access",
            effect="allow",
            roles=[],
            resources=["*"],
            conditions={"eq": {"user.id": "resource.owner"}},
        )
        enforcer.add_policy(policy)

        check_owner = PermissionCheck(
            actor_id="user-1",
            actor_type="user",
            role="viewer",
            resource="report",
            action="read",
            attributes={"owner": "user-1"},
        )
        assert enforcer.check_access(check_owner) is True

        check_not_owner = PermissionCheck(
            actor_id="user-1",
            actor_type="user",
            role="viewer",
            resource="report",
            action="read",
            attributes={"owner": "user-2"},
        )
        assert enforcer.check_access(check_not_owner) is False

    def test_remove_policy(self, enforcer: ABACEnforcer):
        policy = AccessPolicy(
            name="temp",
            effect="allow",
            roles=["admin"],
            resources=["*"],
        )
        enforcer.add_policy(policy)
        assert len(enforcer.get_applicable_policies(
            PermissionCheck(actor_id="a", actor_type="user", role="admin", resource="x", action="r")
        )) == 1

        enforcer.remove_policy(policy.id)
        assert len(enforcer.get_applicable_policies(
            PermissionCheck(actor_id="a", actor_type="user", role="admin", resource="x", action="r")
        )) == 0

    def test_evaluate_condition_gt(self, enforcer: ABACEnforcer):
        result = enforcer.evaluate_condition(
            {"gt": {"resource.priority": 5}},
            {"resource": {"priority": 10, "type": "tower"}},
        )
        assert result is True

        result = enforcer.evaluate_condition(
            {"gt": {"resource.priority": 10}},
            {"resource": {"priority": 5, "type": "tower"}},
        )
        assert result is False

    def test_evaluate_condition_in(self, enforcer: ABACEnforcer):
        result = enforcer.evaluate_condition(
            {"in": {"user.department": ["engineering", "ops"]}},
            {"user": {"department": "engineering"}},
        )
        assert result is True

        result = enforcer.evaluate_condition(
            {"in": {"user.department": ["engineering", "ops"]}},
            {"user": {"department": "finance"}},
        )
        assert result is False

    def test_evaluate_condition_contains(self, enforcer: ABACEnforcer):
        result = enforcer.evaluate_condition(
            {"contains": {"user.role": "admin"}},
            {"user": {"role": "super_admin"}},
        )
        assert result is True

    def test_evaluate_condition_match(self, enforcer: ABACEnforcer):
        result = enforcer.evaluate_condition(
            {"match": {"resource.id": "^twr-"}},
            {"resource": {"id": "twr-001"}},
        )
        assert result is True

        result = enforcer.evaluate_condition(
            {"match": {"resource.id": "^twr-"}},
            {"resource": {"id": "insp-001"}},
        )
        assert result is False

    def test_evaluate_condition_and(self, enforcer: ABACEnforcer):
        result = enforcer.evaluate_condition(
            {"and": [{"eq": {"user.role": "admin"}}, {"eq": {"resource.type": "tower"}}]},
            {"user": {"role": "admin"}, "resource": {"type": "tower"}},
        )
        assert result is True

        result = enforcer.evaluate_condition(
            {"and": [{"eq": {"user.role": "admin"}}, {"eq": {"resource.type": "mission"}}]},
            {"user": {"role": "admin"}, "resource": {"type": "tower"}},
        )
        assert result is False

    def test_evaluate_condition_or(self, enforcer: ABACEnforcer):
        result = enforcer.evaluate_condition(
            {"or": [{"eq": {"user.role": "admin"}}, {"eq": {"user.role": "super_admin"}}]},
            {"user": {"role": "viewer"}},
        )
        assert result is False

        result = enforcer.evaluate_condition(
            {"or": [{"eq": {"user.role": "admin"}}, {"eq": {"user.role": "viewer"}}]},
            {"user": {"role": "viewer"}},
        )
        assert result is True

    def test_evaluate_condition_not(self, enforcer: ABACEnforcer):
        result = enforcer.evaluate_condition(
            {"not": {"eq": {"user.role": "admin"}}},
            {"user": {"role": "viewer"}},
        )
        assert result is True

        result = enforcer.evaluate_condition(
            {"not": {"eq": {"user.role": "admin"}}},
            {"user": {"role": "admin"}},
        )
        assert result is False

    def test_get_applicable_policies_role_match(self, enforcer: ABACEnforcer):
        policy = AccessPolicy(
            name="test", effect="allow", roles=["admin"], resources=["*"]
        )
        enforcer.add_policy(policy)

        applicable = enforcer.get_applicable_policies(
            PermissionCheck(actor_id="a", actor_type="user", role="admin", resource="x", action="r")
        )
        assert len(applicable) == 1

        applicable = enforcer.get_applicable_policies(
            PermissionCheck(actor_id="a", actor_type="user", role="viewer", resource="x", action="r")
        )
        assert len(applicable) == 0

    def test_get_applicable_policies_resource_match(self, enforcer: ABACEnforcer):
        policy = AccessPolicy(
            name="test", effect="allow", roles=[], resources=["tower", "inspection"]
        )
        enforcer.add_policy(policy)

        applicable = enforcer.get_applicable_policies(
            PermissionCheck(actor_id="a", actor_type="user", role="admin", resource="tower", action="r")
        )
        assert len(applicable) == 1

        applicable = enforcer.get_applicable_policies(
            PermissionCheck(actor_id="a", actor_type="user", role="admin", resource="mission", action="r")
        )
        assert len(applicable) == 0

    def test_get_applicable_policies_wildcard(self, enforcer: ABACEnforcer):
        policy = AccessPolicy(
            name="test", effect="allow", roles=[], resources=["*"]
        )
        enforcer.add_policy(policy)

        applicable = enforcer.get_applicable_policies(
            PermissionCheck(actor_id="a", actor_type="user", role="admin", resource="anything", action="r")
        )
        assert len(applicable) == 1

    def test_abac_singleton(self):
        e1 = get_abac_enforcer()
        e2 = get_abac_enforcer()
        assert e1 is e2

    def test_default_policies_exist(self):
        enforcer = get_abac_enforcer()
        # Should have at least the 3 default policies
        applicable = enforcer.get_applicable_policies(
            PermissionCheck(actor_id="a", actor_type="user", role="super_admin", resource="tower", action="r")
        )
        assert len(applicable) >= 1


# ── TokenBlacklist Tests ──────────────────────────────────────────────────


class TestTokenBlacklist:
    @pytest.fixture
    def blacklist(self) -> TokenBlacklist:
        return TokenBlacklist(max_entries=100)

    @pytest.mark.asyncio
    async def test_blacklist_token(self, blacklist: TokenBlacklist):
        jti = str(uuid.uuid4())
        await blacklist.blacklist(jti)
        assert await blacklist.is_blacklisted(jti) is True

    @pytest.mark.asyncio
    async def test_not_blacklisted(self, blacklist: TokenBlacklist):
        jti = str(uuid.uuid4())
        assert await blacklist.is_blacklisted(jti) is False

    @pytest.mark.asyncio
    async def test_blacklist_with_expiry(self, blacklist: TokenBlacklist):
        jti = str(uuid.uuid4())
        expires = datetime.now(UTC) + timedelta(hours=1)
        await blacklist.blacklist(jti, expires)
        assert await blacklist.is_blacklisted(jti) is True

    @pytest.mark.asyncio
    async def test_auto_cleanup_expired(self, blacklist: TokenBlacklist):
        jti = str(uuid.uuid4())
        expires = datetime.now(UTC) - timedelta(seconds=1)
        await blacklist.blacklist(jti, expires)
        # is_blacklisted should clean up expired tokens
        assert await blacklist.is_blacklisted(jti) is False

    @pytest.mark.asyncio
    async def test_cleanup_removes_expired(self, blacklist: TokenBlacklist):
        jti = str(uuid.uuid4())
        expires = datetime.now(UTC) - timedelta(seconds=1)
        await blacklist.blacklist(jti, expires)
        removed = await blacklist.cleanup()
        assert removed == 1
        assert await blacklist.is_blacklisted(jti) is False

    @pytest.mark.asyncio
    async def test_get_size(self, blacklist: TokenBlacklist):
        assert await blacklist.get_size() == 0
        await blacklist.blacklist(str(uuid.uuid4()))
        assert await blacklist.get_size() == 1

    @pytest.mark.asyncio
    async def test_multiple_blacklist(self, blacklist: TokenBlacklist):
        jtis = [str(uuid.uuid4()) for _ in range(10)]
        for jti in jtis:
            await blacklist.blacklist(jti)
        assert await blacklist.get_size() == 10

    @pytest.mark.asyncio
    async def test_concurrent_blacklist(self, blacklist: TokenBlacklist):
        async def add_jti(jti: str):
            await blacklist.blacklist(jti)

        tasks = [add_jti(str(uuid.uuid4())) for _ in range(20)]
        await asyncio.gather(*tasks)
        assert await blacklist.get_size() == 20

    @pytest.mark.asyncio
    async def test_get_token_blacklist_singleton(self):
        b1 = await get_token_blacklist()
        b2 = await get_token_blacklist()
        assert b1 is b2


# ── InputValidator Tests ──────────────────────────────────────────────────


class TestInputValidator:
    def test_sanitize_string_removes_html(self):
        result = InputValidator.sanitize_string("<script>alert('xss')</script>Hello")
        assert result == "alert('xss')Hello"

    def test_sanitize_string_truncates(self):
        long_str = "a" * 2000
        result = InputValidator.sanitize_string(long_str, max_length=100)
        assert len(result) == 100

    def test_sanitize_string_removes_control_chars(self):
        result = InputValidator.sanitize_string("hello\x00world\x1f")
        assert result == "helloworld"

    def test_sanitize_string_handles_non_string(self):
        assert InputValidator.sanitize_string(123) == ""

    def test_sanitize_email(self):
        assert InputValidator.sanitize_email("  User@Example.COM  ") == "user@example.com"

    def test_sanitize_email_handles_non_string(self):
        assert InputValidator.sanitize_email(None) == ""

    def test_validate_uuid_valid(self):
        valid = str(uuid.uuid4())
        assert InputValidator.validate_uuid(valid) is True

    def test_validate_uuid_invalid(self):
        assert InputValidator.validate_uuid("not-a-uuid") is False
        assert InputValidator.validate_uuid("") is False
        assert InputValidator.validate_uuid(None) is False

    def test_validate_uuid_non_string(self):
        assert InputValidator.validate_uuid(12345) is False

    def test_strip_html(self):
        assert InputValidator.strip_html("<b>bold</b>") == "bold"
        assert InputValidator.strip_html("no html") == "no html"
        assert InputValidator.strip_html(123) == ""

    def test_sanitize_filename_removes_path_traversal(self):
        assert ".." not in InputValidator.sanitize_filename("../../../etc/passwd")
        result = InputValidator.sanitize_filename("../../../etc/passwd")
        assert result == "etc_passwd"

    def test_sanitize_filename_removes_special_chars(self):
        result = InputValidator.sanitize_filename("file<>:\"/\\|?*.txt")
        assert "/" not in result
        assert "\\" not in result

    def test_sanitize_filename_handles_empty(self):
        assert InputValidator.sanitize_filename("") == "unnamed"
        assert InputValidator.sanitize_filename(None) == "unnamed"

    def test_sanitize_filename_preserves_extension(self):
        result = InputValidator.sanitize_filename("report.pdf")
        assert result == "report.pdf"

    def test_validate_allowed_values(self):
        assert InputValidator.validate_allowed_values("admin", ["admin", "user"]) is True
        assert InputValidator.validate_allowed_values("root", ["admin", "user"]) is False

    def test_sanitize_for_display(self):
        result = InputValidator.sanitize_for_display("<script>alert('x')</script>")
        assert "&lt;" in result
        assert "&gt;" in result
        assert "<script>" not in result


# ── SecuritySettings Tests ────────────────────────────────────────────────


class TestSecuritySettings:
    def test_default_settings(self):
        settings = SecuritySettings()
        assert settings.argon2_time_cost == 2
        assert settings.argon2_memory_cost == 19456
        assert settings.argon2_parallelism == 1
        assert settings.max_login_attempts == 5
        assert settings.lockout_minutes == 15
        assert settings.mfa_totp_issuer == "AeroTwin AI"
        assert settings.rate_limit_per_ip == 100
        assert settings.csrf_enabled is True
        assert settings.blacklist_on_logout is True
        assert settings.rotate_refresh_on_use is True
        assert settings.ai_max_prompt_length == 10000

    def test_get_settings_singleton(self):
        s1 = get_security_settings()
        s2 = get_security_settings()
        assert s1 is s2

    def test_settings_env_prefix(self):
        settings = SecuritySettings()
        assert settings.model_config.get("env_prefix") == "AEROTWIN_SECURITY_"


# ── SecurityEvent Model Tests ─────────────────────────────────────────────


class TestSecurityEvent:
    def test_create_security_event(self):
        event = SecurityEvent(
            event_type="auth.login.success",
            severity="info",
            actor="user-123",
            actor_type="user",
        )
        assert event.event_type == "auth.login.success"
        assert event.severity == "info"
        assert event.actor == "user-123"
        assert event.id is not None
        assert event.timestamp is not None

    def test_default_values(self):
        event = SecurityEvent(event_type="test.event")
        assert event.severity == "info"
        assert event.actor == "system"
        assert event.actor_type == "system"
        assert event.details == {}

    def test_with_all_fields(self):
        now = datetime.now(UTC)
        event = SecurityEvent(
            event_type="security.rate_limit.exceeded",
            severity="warning",
            actor="user-456",
            actor_type="user",
            resource="api",
            resource_id="/api/v1/towers",
            details={"limit": 100, "window": 60},
            ip_address="192.168.1.1",
            user_agent="pytest/1.0",
            request_id="req-001",
            correlation_id="corr-001",
            timestamp=now,
            workflow_id="wf-001",
        )
        assert event.resource == "api"
        assert event.resource_id == "/api/v1/towers"
        assert event.ip_address == "192.168.1.1"
        assert event.request_id == "req-001"
        assert event.workflow_id == "wf-001"
        assert event.timestamp == now

    def test_unique_ids(self):
        e1 = SecurityEvent(event_type="test.1")
        e2 = SecurityEvent(event_type="test.2")
        assert e1.id != e2.id

    def test_details_dict(self):
        event = SecurityEvent(
            event_type="test.event",
            details={"key": "value", "nested": {"inner": True}},
        )
        assert event.details["key"] == "value"
        assert event.details["nested"]["inner"] is True
