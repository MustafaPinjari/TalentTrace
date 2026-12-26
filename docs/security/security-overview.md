# Security Overview

> **Status Summary:** Email-based session authentication, password hashing, active-account checks, server-side institution membership resolution, centralized DRF permission codes (`HasPermissionCode`), consent-scoped recruiter isolation, protected student academic fields, and SHA-256 hash-chained `AuditEvent` logging are `IMPLEMENTED_AND_TESTED` (`20` SQLite-backed tests passing in `services/core-api`). Production security hardening and live PostgreSQL integration remain pending.

![Security and Trust Boundaries](../../assets/diagrams/security-trust-boundaries.svg)

## Implemented Controls (`IMPLEMENTED_AND_TESTED` on SQLite Test Settings)

1. **Zero Secrets in Source Control:** Runtime credentials (`DJANGO_SECRET_KEY`, `POSTGRES_PASSWORD`, `LLM_API_KEY`) are read via environment variables; `.env` files are excluded by `.gitignore`.
2. **Email-First Authentication & Password Handling (`accounts`):**
   - `UserManager.normalize_email` normalizes emails to lowercase.
   - Passwords are stored using Django's `set_password()` hashing and validated via `AUTH_PASSWORD_VALIDATORS`.
   - `EmailLoginView` uses Django `authenticate()` / `login()` (`SessionAuthentication`) and rejects inactive accounts (`is_active=False`) with `401 Unauthorized`.
3. **Server-Side Tenant Resolution (`tenants/scoping.py`):**
   - `resolve_verified_membership()` never trusts client-supplied tenant IDs as authorization claims. URL `institution_id` kwargs and optional `X-Institution-Id` headers act solely as selectors verified against active `InstitutionMembership` rows (`is_active=True`, `status='active'`, `institution.is_active=True`, `user.is_active=True`).
   - Conflicting selectors, missing memberships, and ambiguous multi-institution requests without a selector raise `403 Forbidden`.
   - Write endpoints reject payloads containing mismatched `institution`, `institution_id`, or `tenant_id` values.
4. **Centralized Role-Based, Ownership & Consent Isolation (`tenants/permission_codes.py`, `tenants/permissions.py`):**
   - `HasPermissionCode` enforces 28 centralized permission codes mapped across the 4 authoritative `MembershipRole` values with separation of duties between T&P operational verification/approval (`tp_officer`), institutional governance/RBAC management (`university_admin`), consent-scoped recruiting (`recruiter`), and student self-service (`student`).
   - Academic dossier fields (`cgpa`, `department`, `graduation_year`) are read-only against student self-update (`students/serializers.py`).
   - Recruiter artifact reads require both `student__is_recruiter_visible=True` and `verification_status="verified"`; drive edits by recruiters require `created_by == request.user`.
5. **Append-Only Hash-Chained Audit Ledger (`audit.AuditEvent`):**
   - Domain mutations (profile consent changes, evidence submission/analysis/verification, competency claims, assessment reviews, drive creation/updates, membership assignments/updates, and human placement decisions) call `AuditEvent.record()` with canonical JSON SHA-256 chaining (`prev_event_hash` -> `event_hash`).
   - `AuditEvent.save()` raises `ValidationError` on ORM updates to existing rows, and `AuditEvent.verify_chain()` detects retrospective database tampering.
6. **Invitation Token Hashing (`tenants.InstitutionInvitation`):**
   - `InstitutionInvitation.issue()` stores only a SHA-256 digest (`token_hash`) with expiry and recipient email validation.

## Pending Security Controls (`PLANNED` / `DOCUMENTED_NOT_IMPLEMENTED`)

The current baseline is **not** production-hardened. The following controls are **not yet implemented**:

| Control | Status | Notes |
|---|---|---|
| Live PostgreSQL 16/19 Role & Runtime Verification | `IMPLEMENTED_NOT_FULLY_VERIFIED` | `psycopg` connection to `127.0.0.1:5433` fails auth for local `talenttrace` role. |
| Stateless JWT / Token Authentication & Rotation | `PLANNED` | Current API uses Django `SessionAuthentication` only. |
| Multi-Factor Authentication (MFA) & Institutional SSO | `PLANNED` | Not implemented in `accounts`. |
| API Rate Limiting / Brute-Force Throttling | `PLANNED` | No DRF throttling classes configured in `settings.py`. |
| Production TLS, Secure Cookie & CSRF Hardening | `PLANNED` | `DEBUG=True` local dev defaults only; `SECURE_SSL_REDIRECT`, HSTS, and `SESSION_COOKIE_SECURE` not enforced for production. |
| PostgreSQL Row-Level Security (RLS) | `PLANNED` | Tenant isolation operates at the Django queryset/permission layer; PostgreSQL RLS policies are not implemented. |
| Service-to-Service Auth (`core-api` ↔ `agent-api`) | `PLANNED` | No shared service tokens or mTLS between services. |
| Assessment Execution Sandbox (`assessment-runner`) | `DOCUMENTED_NOT_IMPLEMENTED` | Threat model and JSON schemas exist, with no executable runtime. |
