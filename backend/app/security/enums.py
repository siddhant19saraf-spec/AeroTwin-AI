from enum import StrEnum


class Role(StrEnum):
    SUPER_ADMIN = "super_admin"
    ADMIN = "admin"
    OPERATIONS_MANAGER = "operations_manager"
    FIELD_ENGINEER = "field_engineer"
    INSPECTOR = "inspector"
    EXECUTIVE = "executive"
    AUDITOR = "auditor"
    VIEWER = "viewer"


class Permission(StrEnum):
    # Tower permissions
    TOWER_READ = "tower:read"
    TOWER_CREATE = "tower:create"
    TOWER_UPDATE = "tower:update"
    TOWER_DELETE = "tower:delete"
    TOWER_LIST = "tower:list"

    # Mission permissions
    MISSION_READ = "mission:read"
    MISSION_CREATE = "mission:create"
    MISSION_UPDATE = "mission:update"
    MISSION_DELETE = "mission:delete"
    MISSION_START = "mission:start"
    MISSION_CANCEL = "mission:cancel"

    # Fleet control permissions
    DRONE_CONTROL = "drone:control"
    CAMERA_CONTROL = "camera:control"

    # Inspection permissions
    INSPECTION_READ = "inspection:read"
    INSPECTION_CREATE = "inspection:create"
    INSPECTION_UPDATE = "inspection:update"
    INSPECTION_DELETE = "inspection:delete"
    INSPECTION_REVIEW = "inspection:review"

    # Defect permissions
    DEFECT_READ = "defect:read"
    DEFECT_CREATE = "defect:create"
    DEFECT_UPDATE = "defect:update"
    DEFECT_DELETE = "defect:delete"
    DEFECT_RESOLVE = "defect:resolve"

    # Digital Twin permissions
    TWIN_READ = "twin:read"
    TWIN_SYNC = "twin:sync"
    TWIN_UPDATE = "twin:update"

    # Prediction permissions
    PREDICT_READ = "predict:read"
    PREDICT_RUN = "predict:run"
    PREDICT_CONFIGURE = "predict:configure"

    # Report permissions
    REPORT_READ = "report:read"
    REPORT_CREATE = "report:create"
    REPORT_DOWNLOAD = "report:download"
    REPORT_DELETE = "report:delete"

    # User management
    USER_READ = "user:read"
    USER_CREATE = "user:create"
    USER_UPDATE = "user:update"
    USER_DELETE = "user:delete"
    USER_MANAGE_ROLES = "user:manage_roles"

    # System administration
    SYSTEM_READ = "system:read"
    SYSTEM_UPDATE = "system:update"
    SYSTEM_METRICS = "system:metrics"
    SYSTEM_LOGS = "system:logs"
    SYSTEM_CONFIG = "system:config"

    # Audit
    AUDIT_READ = "audit:read"
    AUDIT_EXPORT = "audit:export"

    # Agent permissions
    AGENT_READ = "agent:read"
    AGENT_EXECUTE = "agent:execute"
    AGENT_CONFIGURE = "agent:configure"

    # Security permissions
    SECURITY_READ = "security:read"
    SECURITY_MANAGE_KEYS = "security:manage_keys"
    SECURITY_MANAGE_MFA = "security:manage_mfa"
    SECURITY_MANAGE_ROLES = "security:manage_roles"

    # Workflow permissions
    WORKFLOW_READ = "workflow:read"
    WORKFLOW_CREATE = "workflow:create"
    WORKFLOW_CANCEL = "workflow:cancel"
    WORKFLOW_PAUSE = "workflow:pause"

    # Notification permissions
    NOTIFICATION_READ = "notification:read"
    NOTIFICATION_SEND = "notification:send"
    NOTIFICATION_MANAGE = "notification:manage"

    # Maintenance permissions
    MAINTENANCE_READ = "maintenance:read"
    MAINTENANCE_CREATE = "maintenance:create"
    MAINTENANCE_SCHEDULE = "maintenance:schedule"
    MAINTENANCE_COMPLETE = "maintenance:complete"

    # MLOps permissions
    ML_MODEL_READ = "ml:model:read"
    ML_MODEL_WRITE = "ml:model:write"
    ML_MODEL_DEPLOY = "ml:model:deploy"
    ML_DATASET_READ = "ml:dataset:read"
    ML_DATASET_WRITE = "ml:dataset:write"
    ML_TRAINING_READ = "ml:training:read"
    ML_TRAINING_RUN = "ml:training:run"
    ML_EVAL_READ = "ml:eval:read"
    ML_EVAL_RUN = "ml:eval:run"
    ML_METRICS_READ = "ml:metrics:read"
    ML_FEEDBACK_READ = "ml:feedback:read"
    ML_FEEDBACK_WRITE = "ml:feedback:write"

    # Observability / SRE permissions
    OBS_DASHBOARD_READ = "obs:dashboard:read"
    OBS_METRICS_READ = "obs:metrics:read"
    OBS_LOGS_READ = "obs:logs:read"
    OBS_ALERTS_READ = "obs:alerts:read"
    OBS_ALERTS_WRITE = "obs:alerts:write"
    OBS_TRACING_READ = "obs:tracing:read"
    OBS_RELIABILITY_READ = "obs:reliability:read"


class SecurityEventType(StrEnum):
    # Authentication events
    LOGIN_SUCCESS = "auth.login.success"
    LOGIN_FAILED = "auth.login.failed"
    LOGOUT = "auth.logout"
    TOKEN_REFRESH = "auth.token.refresh"
    TOKEN_REVOKED = "auth.token.revoked"
    PASSWORD_CHANGED = "auth.password.changed"
    PASSWORD_RESET_REQUESTED = "auth.password.reset_requested"
    PASSWORD_RESET_COMPLETED = "auth.password.reset_completed"
    MFA_ENABLED = "auth.mfa.enabled"
    MFA_DISABLED = "auth.mfa.disabled"
    MFA_VERIFIED = "auth.mfa.verified"
    MFA_FAILED = "auth.mfa.failed"
    ACCOUNT_LOCKED = "auth.account.locked"
    ACCOUNT_UNLOCKED = "auth.account.unlocked"
    USER_DEACTIVATED = "auth.user.deactivated"
    USER_ACTIVATED = "auth.user.activated"
    EMAIL_VERIFIED = "auth.email.verified"
    EMAIL_VERIFICATION_SENT = "auth.email.verification_sent"
    WS_CONNECTED = "auth.ws.connected"
    WS_UNAUTHORIZED = "auth.ws.unauthorized"

    # Authorization events
    PERMISSION_DENIED = "authz.permission.denied"
    ROLE_CHANGED = "authz.role.changed"
    API_KEY_CREATED = "authz.api_key.created"
    API_KEY_REVOKED = "authz.api_key.revoked"
    API_KEY_USED = "authz.api_key.used"

    # Security events
    RATE_LIMIT_EXCEEDED = "security.rate_limit.exceeded"
    CSRF_DETECTED = "security.csrf.detected"
    SUSPICIOUS_ACTIVITY = "security.suspicious.activity"
    BLOCKED_IP = "security.ip.blocked"
    INVALID_TOKEN = "security.token.invalid"

    # AI security events
    PROMPT_INJECTION_DETECTED = "ai.prompt_injection.detected"
    SENSITIVE_DATA_ACCESSED = "ai.sensitive_data.accessed"
    TOOL_PERMISSION_DENIED = "ai.tool.permission_denied"


class MFAMethod(StrEnum):
    TOTP = "totp"
    EMAIL = "email"
    SMS = "sms"
    WEBAUTHN = "webauthn"


class TokenType(StrEnum):
    ACCESS = "access"
    REFRESH = "refresh"
    API_KEY = "api_key"
    SERVICE = "service"
    EMAIL_VERIFICATION = "email_verification"
    PASSWORD_RESET = "password_reset"
    MFA_SETUP = "mfa_setup"


class AuthProvider(StrEnum):
    LOCAL = "local"
    FIREBASE = "firebase"
    OAUTH2 = "oauth2"
    SAML = "saml"
