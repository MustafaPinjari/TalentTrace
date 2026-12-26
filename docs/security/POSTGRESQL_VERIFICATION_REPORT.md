# PostgreSQL 16/19 Verification Report (Phase 1)

**Status:** `BLOCKED` (Live PostgreSQL authentication awaits superuser role provisioning)  
**Target Host & Port:** `127.0.0.1:5433` (`.env` targets `POSTGRES_DB=talenttrace_dev`, `POSTGRES_USER=talenttrace`, `POSTGRES_PORT=5433`)

---

## 1. Investigation Findings

1. **Installed Binaries:** Local Windows host has both `PostgreSQL 16` (`C:\Program Files\PostgreSQL\16\bin\psql.exe`) and `PostgreSQL 19` (`19.0`) installed.
2. **Service Reachability:** Django `psycopg` connects to TCP `127.0.0.1:5433` and reaches the PostgreSQL authentication handshake.
3. **Authentication Failure:** Running `python services/core-api/manage.py showmigrations --plan` fails with:
   ```text
   psycopg.OperationalError: connection failed: connection to server at "127.0.0.1", port 5433 failed:
   FATAL: password authentication failed for user "talenttrace"
   ```
4. **Root Cause:** The host `postgres` superuser has not yet provisioned the `talenttrace` login role / `talenttrace_dev` database on port `5433` (or `POSTGRES_PASSWORD` in `services/core-api/.env` does not match the database role's password). Automated agents cannot retrieve or bypass the `postgres` superuser password.

---

## 2. Configuration Hardening Implemented (`services/core-api/config/settings.py`)

- Enabled **`ATOMIC_REQUESTS = True`** on the PostgreSQL database configuration so API views execute within clean database transactions.
- Enabled **`CONN_HEALTH_CHECKS = True`** alongside `CONN_MAX_AGE = 60`.
- Added environment-driven `POSTGRES_SSLMODE` option (defaulting cleanly for local loopback while supporting `require` / `verify-full` in staging/production).
- Preserved `config/settings_test.py` (`sqlite3`) explicitly for sandboxed CI/automated test execution without claiming PostgreSQL pass status.
- Added idempotent interactive setup scripts: [setup-postgres.sql](../../scripts/setup-postgres.sql) and [setup-postgres.bat](../../scripts/setup-postgres.bat).

---

## 3. Verification Status Matrix

| Check | Status | Notes |
|---|---|---|
| Django `settings.py` PostgreSQL config syntax | `PASS` | `manage.py check` passes locally |
| Live PostgreSQL authentication (`talenttrace@127.0.0.1:5433`) | `BLOCKED` | `FATAL: password authentication failed for user "talenttrace"` |
| PostgreSQL schema migrations (`manage.py migrate`) | `BLOCKED` | Depends on role/DB provisioning |
| Full Django test suite on PostgreSQL | `BLOCKED` | Executed on SQLite (`config.settings_test`) instead |
| PostgreSQL Row-Level Security (RLS) enforcement | `NOT_IMPLEMENTED` | Tenant isolation enforced in Django ORM/permissions layer |

---

## 4. Operator Remediation Steps

Run from the repository root (when prompted, enter the host `postgres` superuser password):

```bat
scripts\setup-postgres.bat
services\core-api\.venv\Scripts\python.exe services\core-api\manage.py migrate
services\core-api\.venv\Scripts\python.exe services\core-api\manage.py test --verbosity=2
```
