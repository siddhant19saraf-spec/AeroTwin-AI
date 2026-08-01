# 🔐 Security Policy

## Supported Versions

We release security patches for the following versions:

| Version | Supported |
|---------|-----------|
| master  | ✅ Yes |
| 1.0.x   | ✅ Yes |
| < 1.0   | ❌ No |

## Reporting a Vulnerability

We take security vulnerabilities seriously. Please report them responsibly.

### Contact

- **Email**: security@aerotwin.ai
- **Response time**: Within 24 hours
- **Acknowledgment**: Within 72 hours

### What to Include

When reporting a vulnerability, please include:

1. **Description**: A clear description of the vulnerability
2. **Impact**: Potential impact (data exposure, RCE, privilege escalation, etc.)
3. **Steps to reproduce**: Detailed reproduction steps
4. **Affected component**: Which service/component is affected
5. **Proposed fix**: If you have a suggested fix

### What NOT to Do

- ❌ Do not exploit the vulnerability
- ❌ Do not disclose publicly before a fix is released
- ❌ Do not share with third parties
- ❌ Do not perform social engineering

### Response Process

1. You report the vulnerability → we acknowledge within 72 hours
2. If accepted → we create a private fix branch and assign a CVSS score
3. If dismissed → we explain why and close the report (you can appeal)
4. We prepare a patch and coordinate release timing
5. After release → we publish a security advisory and credit you (if desired)

### Bounty Program

We do not currently offer a formal bug bounty program, but we deeply appreciate security research and will publicly credit contributors who report valid vulnerabilities.

## Security Measures in AeroTwin AI

### Authentication & Authorization
- JWT access/refresh token rotation
- API key authentication with scopes
- RBAC (6 roles: super_admin, admin, operations_manager, field_engineer, inspector, viewer)
- ABAC policies for fine-grained resource access
- Google Sign-In (OIDC)

### Data Protection
- Argon2id password hashing
- AES-256 encryption at rest
- TLS 1.3 in transit
- Rate limiting (Redis-backed, per-user and per-IP)
- CSRF protection (double-submit cookie pattern)
- Security headers (CSP, HSTS, X-Frame-Options, X-Content-Type-Options)

### Infrastructure Security
- Cloud Armor WAF (production)
- IAM least-privilege principle
- Secret Manager for all secrets
- VPC Service Controls
- Boot-time guard against dev secrets in production

### AI Security
- Prompt injection filtering
- Input validation on all AI inputs
- Rate-limited AI endpoints
- Audit logging for all AI decisions

## CVE Policy

- CVE IDs are requested for all confirmed High/Critical vulnerabilities
- Advisories are published on GitHub Security Advisories
- CVE credits are shared with reporters upon request
