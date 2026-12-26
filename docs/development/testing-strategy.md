# Testing Strategy

> **Status Summary:**
> - **Core API (`accounts` & `tenants`):** `14` automated unit and DRF API permission tests **PASS** using explicit SQLite test settings (`config/settings_test.py`).
> - **PostgreSQL 16 Integration Testing:** **PENDING** — host PostgreSQL 16 is configured in `config/settings.py`, but the `talenttrace` role/database has not been provisioned (`FATAL: password authentication failed for user "talenttrace"`).
> - **Agent API (`services/agent-api`):** `4` structural/smoke tests **PASS** (testing `/health`, `/docs`, `/api/v1/orchestration/graph`, and static graph state guard).
> - **Security Testing Disclaimer:** Only automated unit and DRF `APIClient` permission tests have been executed. No production penetration testing, load testing, or full security verification has been performed.

## Observed Verification Commands & Results

### 1. Core API (`services/core-api`) — Phase 2.1 Verification

Executed from `services/core-api` using `.venv/Scripts/python.exe`:

| Check | Command | Observed Result |
|---|---|---|
| Default PostgreSQL settings check | `python manage.py check` | **PASS** (`System check identified no issues (0 silenced).`) |
| Test settings check | `python manage.py check --settings=config.settings_test` | **PASS** (`System check identified no issues (0 silenced).`) |
| Migration consistency check | `python manage.py makemigrations --check --dry-run --settings=config.settings_test` | **PASS** (`No changes detected`) |
| OpenAPI schema validation | `python manage.py spectacular --validate --fail-on-warn --settings=config.settings_test` | **PASS** (`0` errors, `0` warnings) |
| SQLite test migrations | `python manage.py migrate --settings=config.settings_test --noinput` | **PASS** (applied `accounts` `0001`/`0002`, `tenants` `0001`, and Django built-ins) |
| Identity, RBAC & tenant isolation suite | `python manage.py test accounts tenants --settings=config.settings_test -v 2` | **PASS** (`14` tests in `17.671s` on in-memory SQLite test DB) |
| Live PostgreSQL 16 migration & tests | `python manage.py migrate` / `python manage.py test` | **PENDING** (requires provisioning host `talenttrace` role & `talenttrace_dev` DB) |

Test breakdown (`14` passing tests):
- `accounts.tests.CustomUserModelAndAuthTests` (`5` tests): email normalization and password hashing, required email validation, superuser flags, session login + `/api/v1/accounts/me/` GET/PATCH, inactive user login rejection.
- `tenants.tests.MultiTenantModelsAndScopingTests` (`4` tests): multi-institution roles per user, inactive membership exclusion, invitation lifecycle/expiry/email mismatch validation, rejection of spoofed or ambiguous client tenant selectors.
- `tenants.tests.TenantAPIPermissionAndIsolationTests` (`5` tests): student self-only access, T&P officer institutional read visibility + cross-tenant denial, explicit recruiter directory scoping, university admin tenant-only assignment + payload tenant spoofing denial, deactivated membership + conflicting `X-Institution-Id` denial.

### 2. Agent API (`services/agent-api`) — Scaffold Verification

| Check | Command | Observed Result |
|---|---|---|
| Structural & graph smoke suite | `python -m unittest discover -s tests -v` | **PASS** (`4` tests: `/health`, `/docs`, `/api/v1/orchestration/graph`, static `requires_human_approval=True` guard) |

### 3. Web (`apps/web`) & Mobile (`apps/mobile`) — Repository Initialization Checks

Verified during initial monorepo setup (no Phase 2.1 UI changes added):
- `apps/web`: `npm run lint` (PASS), `npm run build` (PASS), `next start` `GET /` (`200`).
- `apps/mobile`: `flutter analyze --no-pub` (PASS, `No issues found!`), `flutter test --no-pub` (PASS, `1` widget test).

## Planned Expansion (`PLANNED`)

- **Core API:** Execute full migration and integration test suite directly against local PostgreSQL 16 once the `talenttrace` role and `talenttrace_dev` database are provisioned.
- **Downstream Domain Suites:** Tests for `students`, `evidence`, `competencies`, `placements`, `assessments`, and `audit` (currently empty default `tests.py` files).
- **Agent API:** Deterministic mocked-LLM reasoning tests once prompt/tool implementations are added.
- **Security Verification:** Rate limiting, CSRF/TLS cookie verification, PostgreSQL RLS testing, and security review before any production deployment.
