# AeroTwin AI — Compliance & Security Standards Mapping

This document maps AeroTwin AI's security controls to the industry
frameworks the platform targets: **OWASP ASVS / API Security Top 10**,
**ISO/IEC 27001 (Annex A)**, **SOC 2 (TSC)**, and **NIST CSF**.

> Status legend: ✅ Implemented · 🟡 Partially implemented / needs
> operationalization · ⬜ Not yet implemented

---

## 1. OWASP API Security Top 10 (2023)

| # | Control | Status | Evidence |
|---|---------|--------|----------|
| API1 | Broken Object Level Authorization | ✅ | `require_permission` RBAC deps; ABAC `owner_access`/`org_isolation` |
| API2 | Broken Authentication | ✅ | JWT access/refresh with type separation, rotation, blacklist, lockout |
| API3 | Broken Object Property Level Authorization | 🟡 | Field-allowlists on profile updates (`PUT /auth/me`); extend per resource |
| API4 | Unrestricted Resource Consumption | ✅ | Rate limiting (IP/user/endpoint), request size limits |
| API5 | Broken Function Level Authorization | ✅ | Role-permission matrix incl. parallel auditor/executive branches |
| API6 | Unrestricted Access to Sensitive Business Flows | 🟡 | Rate limits + audit; add challenge-based flows for high-risk ops |
| API7 | Server-Side Request Forgery | 🟡 | Input validation exists; enforce URL allow-lists for outbound calls |
| API8 | Security Misconfiguration | ✅ | Security headers middleware, CORS allow-list, debug-gated docs |
| API9 | Improper Inventory Management | 🟡 | `/api/v1/health` + version endpoint; maintain API inventory in `docs/api-spec/` |
| API10 | Unsafe Consumption of APIs | ✅ | AI security layer (sensitive patterns, prompt limits, tool gating) |

## 2. OWASP ASVS (4.x) — Highlights

| ASVS Section | Status | Notes |
|--------------|--------|-------|
| V2 Authentication | ✅ | Argon2, MFA (TOTP), lockout, email verification, OAuth 2.0 / SSO |
| V3 Session Management | ✅ | JWT session model, refresh rotation, jti blacklisting, session timeout (frontend idle logout, 15 min) |
| V4 Access Control | ✅ | RBAC + ABAC; deny-overrides; tenant isolation |
| V6 Stored Cryptography | ✅ | Fernet field encryption, Secret Manager, key rotation script |
| V9 Communications | ✅ | TLS everywhere, HSTS + preload |
| V10 Malicious Code | 🟡 | Dependency/container scanning (Trivy) in CI; SBOM roadmap |
| V11 Business Logic | 🟡 | Idempotency keys, rate limits; add transaction-level validation |
| V12 Files & Resources | 🟡 | Upload validation in vision/media pipeline; MIME + size checks |
| V14 Configuration | ✅ | Typed settings, env-driven config, debug-gated docs |

## 3. ISO/IEC 27001 — Annex A Mapping (2022)

| Clause | Control | Status | Notes |
|--------|---------|--------|-------|
| A.5.15 | Access Control | ✅ | RBAC matrix + ABAC policies |
| A.5.16 | Identity Management | ✅ | User lifecycle, SSO (Google OAuth 2.0) |
| A.5.17 | Authentication Information | ✅ | Argon2, MFA, lockout, rotation |
| A.5.18 | Access Rights | ✅ | Role-permission matrix; auditor parallel branch |
| A.5.24 | Security Incident Management | 🟡 | Security events + alerts; incident runbooks roadmap |
| A.5.28 | Collection of Evidence | ✅ | Audit recorder, security event log |
| A.5.33 | Protection of Records | 🟡 | Audit retention policy TBD |
| A.6.7 | Remote Working / Mobile | 🟡 | MFA required flag for production |
| A.8.2 | Information Classification | 🟡 | ABAC classification attribute exists; label policy TBD |
| A.8.9 | Management of Technical Vulnerabilities | 🟡 | Trivy in CI; patch cadence TBD |
| A.8.10 | Information Security Monitoring | ✅ | SecurityMonitor + metrics + OTel traces |
| A.8.12 | Data Leakage Prevention | ✅ | AI sensitive-pattern scanning, CSP, Referrer-Policy |
| A.8.13 | Backup / Restoration | ✅ | Cloud SQL PITR, GCS versioning (see DR docs) |
| A.8.16 | Monitoring Activities | ✅ | Prometheus metrics, audit events |
| A.8.24 | Use of Cryptography | ✅ | Fernet + TLS + key rotation script |

## 4. SOC 2 Trust Services Criteria (TSC)

| Category | Criteria highlights | Status | Notes |
|----------|--------------------|--------|-------|
| Security (CC) | CC6.1–CC6.8 logical & physical access | ✅ | RBAC/ABAC, MFA, SSO, WS auth, security headers |
| | CC7.1–CC7.4 monitoring | ✅ | SecurityMonitor events, audit API (`/api/v1/audit/*`), OTel, alerts |
| | CC8.1 change management | ✅ | CI/CD gates: lint, 1021+ tests, Trivy scans |
| | CC9.1 risk mitigation | ✅ | Rate limiting, tenant isolation, encryption |
| Availability (A1) | A1.2–A1.3 incident/DR | ✅ | DR plan, RTO/RPO in `docs/deployment/disaster-recovery.md` |
| Confidentiality | C1.1/C1.2 | ✅ | Fernet field encryption, Secret Manager, CSP |
| Processing Integrity | PI1.1–PI1.5 | 🟡 | Idempotency implemented; formal controls documentation TBD |
| Privacy (P) | P4.1–P4.5 | 🟡 | Consent/notice flows for personal data TBD |

## 5. NIST Cybersecurity Framework (CSF 2.0)

| Function | Status | Key evidence |
|----------|--------|--------------|
| GOVERN | 🟡 | Security architecture doc, config-as-code, compliance mapping (this doc) |
| IDENTIFY | ✅ | Asset inventory in Terraform; vulnerability scanning in CI |
| PROTECT | ✅ | Identity/access, encryption, headers, network policies, backups |
| DETECT | ✅ | SecurityMonitor, audit events, metrics, OTel traces, rate-limit alerts |
| RESPOND | 🟡 | Alerting hooks exist; runbook automation roadmap |
| RECOVER | ✅ | PITR, GCS versioning, DR runbooks, infrastructure-as-code redeploy |

## 6. Security Operations Checklist (Production Go-Live)

- [ ] Set production `JWT_SECRET_KEY`, `FIELD_ENCRYPTION_KEY` (generate via
      `infrastructure/scripts/rotate-secrets.sh`), and store in Secret Manager.
- [ ] On key rotation, deploy with `FIELD_ENCRYPTION_PREVIOUS_KEYS` until
      existing rows are re-encrypted with the active key.
- [ ] Enable `SECRET_MANAGER_ENABLED=true` for production so secrets resolve
      from Google Secret Manager when env vars are absent.
- [ ] Configure `GOOGLE_OAUTH_CLIENT_ID` / `GOOGLE_OAUTH_CLIENT_SECRET` and
      register redirect URIs in GCP.
- [ ] Force MFA: set `AEROTWIN_SECURITY_MFA_REQUIRED=true` for privileged roles.
- [ ] Review rate-limit values per environment
      (`AEROTWIN_SECURITY_RATE_LIMIT_*`).
- [ ] Enable Cloud Armor + WAF policies (see `docs/architecture/cloud-architecture.md`).
- [ ] Confirm HSTS + preload header present in production responses.
- [ ] Schedule key rotation (Fernet) and audit-log retention policies.
- [ ] Run full test suite (`pytest tests/ --no-cov`) and `npx tsc --noEmit`
      in CI before every release.

## 7. Audit Event Types (subset)

| Event | Type |
|-------|------|
| Login success / failure | `auth.login.success` / `auth.login.failed` |
| Token refresh / revoke | `auth.token.refresh` / `auth.token.revoked` |
| MFA lifecycle | `auth.mfa.enabled|disabled|verified|failed` |
| Account lockout | `auth.account.locked` / `auth.account.unlocked` |
| WebSocket connect / reject | `auth.ws.connected` / `auth.ws.unauthorized` |
| Permission denied | `authz.permission.denied` |
| API key lifecycle | `authz.api_key.created|revoked|used` |
| AI security | `ai.prompt_injection.detected`, `ai.sensitive_data.accessed`, `ai.tool.permission_denied` |
