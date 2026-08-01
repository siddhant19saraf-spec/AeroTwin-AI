# AeroTwin AI — Security Architecture

## 1. Security Model Overview

AeroTwin AI follows a defense-in-depth model across five layers:

| Layer | Controls |
|-------|----------|
| Identity | JWT auth, refresh rotation, MFA (TOTP), Google OAuth 2.0 / SSO, account lockout |
| Authorization | RBAC (roles + hierarchy), ABAC (attributes, org isolation, region), API keys |
| Transport & Edge | TLS, HSTS, CSP, Cloud Armor, WAF, CORS allow-list |
| Application | Rate limiting, CSRF, input validation, idempotency, WebSocket token auth, security headers |
| Data | Fernet field-level encryption, Secret Manager, least-privilege IAM |

All authorization decisions combine **RBAC roles** with **ABAC attribute
checks**; deny rules always override allow rules.

## 2. Identity & Authentication

### 2.1 Token Model (`backend/app/auth/jwt.py`)
- **Access tokens**: short-lived (default 15 min), held in browser memory only.
- **Refresh tokens**: long-lived (default 30 days), rotated on every use
  (refresh-token reuse detection, `detect_token_reuse`), revocable via
  blacklist (`backend/app/security/token_blacklist.py`).
- Claims include `sub`, `role`, `permissions`, `type`, `iss`, `iat`, `exp`,
  `jti`, and `token_family` (rotation chain linking).
- The `type` claim prevents refresh tokens from being used as access tokens.

### 2.2 Password Security
- Passwords hashed with **Argon2** (configurable cost via
  `AEROTWIN_SECURITY_*` settings in `backend/app/security/config.py`).
- Account lockout after 5 failed attempts (15 min), failed-login tracking,
  and security event auditing per attempt.

### 2.3 MFA
- TOTP via `pyotp` (setup/verify/disable endpoints under `/api/v1/auth/mfa/*`),
  issuer "AeroTwin AI".

### 2.4 Google OAuth 2.0 / SSO (`backend/app/auth/oauth.py`)
- **Authorization-code flow**: `GET /api/v1/auth/oauth/authorize-url` builds
  the Google authorization URL (state + nonce for CSRF/replay protection);
  `POST /api/v1/auth/oauth/code` exchanges the code server-side.
- **Google Sign-In tokens**: `POST /api/v1/auth/oauth/google` verifies the
  ID token directly (RS256 signature via Google JWKS, issuer, audience,
  expiry, `email_verified`).
- **Account linking**: users are linked by verified email (`google_sub`
  column, unique). A verified Google identity creates a user on first login;
  email-mismatch conflicts are rejected.
- Configuration: `GOOGLE_OAUTH_CLIENT_ID`, `GOOGLE_OAUTH_CLIENT_SECRET`,
  `GOOGLE_OAUTH_ISSUER` (see `backend/app/config.py`).

## 3. Authorization

### 3.1 RBAC (`backend/app/security/rbac.py`)
Roles: `super_admin`, `admin`, `operations_manager`, `field_engineer`,
`inspector`, `executive`, `auditor`, `viewer`.

- `super_admin` holds every permission; `admin` inherits all but
  `security:manage_roles`.
- Operational roles inherit from the roles below them.
- `executive` and `auditor` are **parallel branches**: read-only, no
  inheritance — auditors get audit/compliance permissions only
  (`audit:read`, `audit:export`, `system:logs`, `security:read`, ...).

FastAPI integration: `require_permission("tower:read")` dependency factory.

### 3.2 ABAC (`backend/app/security/abac.py`)
Attributes: `user` (id, role, region, department, **organization**, **team**),
`resource` (type, id, owner, region, classification, status, **organization**),
`environment` (time, IP, user agent, MFA status).

Default policies:
1. `admin_access` — allow admins on all resources (priority 100).
2. `region_restricted` — field engineers/inspectors scoped to their region (priority 50).
3. `org_isolation` — **deny** cross-organization resource access for any
   tenant-scoped request; enforced for all roles including admins (priority 200).
4. `owner_access` — users may access resources they created (priority 40).

Condition language supports `eq`, `neq`, `gt`, `gte`, `lt`, `lte`, `in`,
`not_in`, `contains`, `match`, and `and`/`or`/`not` composition.

### 3.3 Multi-tenancy (`backend/app/models/organization.py`)
- `organizations` and `teams` tables; users carry `organization_id`/`team_id`
  (Alembic migration `0005_organizations_teams.py`).
- Tenant isolation is enforced at the ABAC layer via `org_isolation`.

## 4. API Protection

| Control | Implementation |
|---------|----------------|
| Rate limiting | `backend/app/security/rate_limiter.py` (per-IP, per-user, per-endpoint; `AEROTWIN_SECURITY_*`) |
| CSRF | `backend/app/security/csrf.py` (signed token, `X-CSRF-Token` header) |
| Input validation | `backend/app/security/input_validation.py` (payload/path/query sanitizers) |
| Idempotency | `backend/app/security/idempotency.py` (repeat-safe mutations) |
| API keys | `backend/app/security/api_key_auth.py` (hashed keys, expiry, revocation) |
| Security headers | `backend/app/security/headers.py` — HSTS, CSP, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, Referrer-Policy, Permissions-Policy (applied globally) |
| CORS | allow-list via `cors_origins_list`; credentials + explicit header allow-list |
| JSON body limits | enforced by FastAPI/Pydantic + middleware limits |
| Endpoint authorization | flight/camera control (`drone:control`, `camera:control`), mission mutations (`mission:create/update/start/cancel`), admin role changes (`user:manage_roles`); all other drone/camera/mission routes require an authenticated user |

Flight-control endpoints (`arm`, `takeoff`, `land`, `rtl`, `hold`,
`emergency-stop`, mission ops, pre-flight checks, simulation) are
**least-privilege**: previously unauthenticated, they now require the
`drone:control` permission (granted to `super_admin`, `admin`,
`operations_manager`) and every invocation is audit-logged.

## 5. WebSocket Security (`backend/app/auth/websocket_auth.py`)

- Every `/api/v1/realtime/ws*` handshake **must** present an access JWT via
  `?access_token=` query parameter or `Sec-WebSocket-Protocol: access_token.<jwt>`.
- The same requirement applies to the device-facing feeds:
  `/api/v1/drones/ws/telemetry` and `/api/v1/camera/ws/camera`.
- Unauthenticated handshakes are closed with code **4401** and audited.
- The authenticated user ID always comes from the verified token claims —
  client-supplied `user_id` parameters are ignored (identity spoofing blocked).
- Connections and rejections produce audit events
  (`auth.ws.connected`, `auth.ws.unauthorized`).

## 6. Data Protection

- **Field-level encryption** (`backend/app/security/encryption.py`): Fernet
  (AES-128-CBC + HMAC-SHA256) with `enc:` prefix; singleton service +
  `encrypt_field`/`decrypt_field` helpers for sensitive fields (API keys,
  credentials, webhook URLs).
- **Key rotation**: the service accepts an active key plus legacy keys
  (`FIELD_ENCRYPTION_PREVIOUS_KEYS`, comma-separated). Encryption always
  uses the active key; decryption tries active then legacy keys, so
  ciphertext written before a rotation stays readable until re-encrypted.
  `infrastructure/scripts/rotate-secrets.sh` now rotates the Fernet key
  (`aerotwin-field-encryption-key`) alongside DB password, JWT secret, and
  API keys.
- When `FIELD_ENCRYPTION_KEY` is unset, a dev-only key is derived from
  `JWT_SECRET_KEY` — **never rely on this in production**.
- **Secrets in production**: Google Secret Manager
  (`infrastructure/terraform/modules/secrets/`) with an optional runtime
  resolver (`backend/app/config_secret_manager.py`): env vars win, then
  Secret Manager (opt-in via `SECRET_MANAGER_ENABLED=true`, in-process
  TTL cache, graceful degradation when the SDK is absent).

## 7. Audit & Observability

- `backend/app/audit/` — tamper-evident audit recorder (config, models,
  recorder) plus a query/export API (`backend/app/audit/api.py`):
  - `GET /api/v1/audit/entries` (filtered, paginated) — `audit:read`
  - `GET /api/v1/audit/entries/{id}` — `audit:read`
  - `GET /api/v1/audit/export` — `audit:export`
  - `GET /api/v1/audit/stats` — `audit:read`
  - `GET /api/v1/audit/security-events` — `audit:read`
  - `DELETE /api/v1/audit/entries` (clear) — `audit:export`
- Instrumented domains: authentication events, drone control actions
  (`drone.arm`, `drone.takeoff`, `drone.mission.*`, pre-flight checks,
  capture, simulation), camera/media actions (`camera.capture`,
  `camera.media.delete`, recording, settings), mission lifecycle
  (`mission.create/update/start/cancel`), administrative actions
  (`user.role.changed`, `user.activated/deactivated`), and every ADK
  agent tool invocation (see §8).
- `backend/app/security/monitoring.py` — `SecurityMonitor` records typed
  `SecurityEvent`s (login success/failure, lockout, token refresh/revoke,
  permission denials, MFA events, WS connect/reject, user
  activate/deactivate, AI security events) and can trigger alerts on
  critical events.
- Structured JSON logging (structlog) through the full middleware chain;
  OpenTelemetry tracing (`TraceMiddleware`) for security-relevant request flows.
- Auditor role exposes read-only audit/system views.

## 8. AI Agent Security (`backend/app/security/ai_security.py`,
   `backend/app/agents/security_callbacks.py`)

- Prompt length limits and sensitive-pattern scanning (API keys, secrets,
  credentials, SSNs, cards).
- Tool-permission gating and sensitive-data access auditing
  (`ai.tool.permission_denied`, `ai.sensitive_data.accessed`).
- **Zero-trust ADK callbacks** wired into **all 11 `LlmAgent`s**
  (executive copilot/fleet analyst/decision support, digital twin,
  drone operations, executive reporting, mission planner, notification,
  predictive maintenance, safety compliance, vision inspector, weather
  intelligence) via `**security_callback_kwargs()`:
  - `before_model_callback` — prompt-injection detection (injection
    short-circuits with an error `LlmResponse` and is audited as
    `agent.security.prompt_injection_blocked`); sensitive data in user
    prompts is redacted (`agent.security.sensitive_data_redacted`).
  - `before_tool_callback` — interactive user tool calls are gated by the
    caller's RBAC permissions from session state; denials short-circuit
    with an error payload and are audited (`agent.security.tool_denied`).
  - `after_tool_callback` — every tool invocation is written to the audit
    trail (`agent.tool.<name>`: actor, args, result).
- Audit failures are best-effort and never break agent execution.

## 9. Infrastructure Security

- GCP: Cloud Armor + WAF, VPC service controls, Cloud IAM least privilege,
  Secret Manager, private networking (see `docs/architecture/cloud-architecture.md`).
- Kubernetes: network policies (`infrastructure/k8s/security/network-policies.yml`),
  ingress TLS, HPA (see `docs/architecture/kubernetes-architecture.md`).
- CI/CD: Trivy container/image scanning in GitHub Actions
  (`.github/workflows/ci.yml`), dependency review.

## 10. Threat Model Quick Reference

| Threat | Mitigation |
|--------|------------|
| Credential stuffing / brute force | Argon2, lockout, rate limiting, audit |
| Token theft | Short TTL, memory-only storage, rotation, reuse detection |
| Session hijacking | Refresh rotation, blacklist on logout |
| Cross-tenant data access | ABAC `org_isolation` deny policy |
| CSRF / XSRF | Signed CSRF tokens |
| XSS / clickjacking | CSP, frame-ancestors, X-Frame-Options |
| Prompt injection | AI security layer + ADK before-model callbacks (block + redact + audit) |
| Unauthorized WS feed access | WS token auth (realtime, drone telemetry, camera) + 4401 rejection + audit |
| Unauthorized flight control | `drone:control` / `camera:control` permissions + audit trail |
| Data-at-rest exposure | Fernet field encryption (rotation-safe), Secret Manager |
