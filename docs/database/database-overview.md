# Database Overview

> **Status Summary:**
> - **PostgreSQL 16 Configuration (`config/settings.py`):** `IMPLEMENTED_NOT_FULLY_VERIFIED` — configured via environment variables, `manage.py check` passes, and host PostgreSQL 16 is listening on `localhost:5432`, **but the local `talenttrace` role/database is not yet provisioned (`FATAL: password authentication failed for user "talenttrace"`), so direct PostgreSQL migration and integration verification remain pending.**
> - **Identity & Tenant Schema (`accounts`, `tenants`):** `IMPLEMENTED_AND_TESTED` via explicit SQLite test configuration (`config/settings_test.py`) with 14 passing tests.
> - **Downstream Domain Tables (`students`, `evidence`, `competencies`, `placements`, `assessments`, `audit`):** `SCAFFOLDED` (empty `models.py` placeholders only).

## Engine Strategy

- **Primary Database Engine:** Locally installed **PostgreSQL 16** (`psycopg[binary]`), configured in `services/core-api/config/settings.py` using `DATABASE_URL` or `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, and `POSTGRES_PORT`.
- **No Docker Policy:** Local development connects directly to the host PostgreSQL 16 server without containers.
- **Explicit Test-Only SQLite Override:** `services/core-api/config/settings_test.py` overrides `DATABASES["default"]` to SQLite strictly when `--settings=config.settings_test` is passed for automated test execution.

## Implemented Migrations

- `accounts/migrations/0001_initial.py` — Initial `accounts.User` custom user model (`AUTH_USER_MODEL = "accounts.User"`).
- `accounts/migrations/0002_alter_user_managers_user_full_name_user_headline_and_more.py` — Custom `UserManager`, `full_name`, `headline`, `phone_number`, `updated_at`, and `role` help text.
- `tenants/migrations/0001_initial.py` — `Institution`, `InstitutionMembership`, and `InstitutionInvitation` with constraints and indexes.

## Local PostgreSQL 16 Setup (Role, Database & Migrations)

1. Verify PostgreSQL 16 is running locally on port `5432`:

```powershell
& "C:\Program Files\PostgreSQL\16\bin\pg_isready.exe" -h localhost -p 5432
```

2. Connect as your PostgreSQL superuser (`postgres`) and create the application role and development database:

```sql
CREATE ROLE talenttrace WITH LOGIN PASSWORD 'your-local-password';
CREATE DATABASE talenttrace_dev OWNER talenttrace;
GRANT ALL PRIVILEGES ON DATABASE talenttrace_dev TO talenttrace;
-- Required on PostgreSQL 15+ so the application user can create tables in public schema:
\c talenttrace_dev
GRANT ALL ON SCHEMA public TO talenttrace;
```

3. Create `services/core-api/.env` from `services/core-api/.env.example` with your matching `POSTGRES_PASSWORD` and a secure `DJANGO_SECRET_KEY`.

4. Run system checks and apply migrations against PostgreSQL 16:

```bash
cd services/core-api
python manage.py check
python manage.py migrate
```

## Editable Implemented Identity & Multi-Tenant ER Diagram

```mermaid
erDiagram
    ACCOUNTS_USER {
        uuid id PK
        string email UK
        string username UK
        string full_name
        string phone_number
        string headline
        string role
        boolean is_active
        boolean is_staff
        boolean is_superuser
        datetime date_joined
        datetime updated_at
    }

    TENANTS_INSTITUTION {
        uuid id PK
        string name
        string slug UK
        string code UK
        string domain
        boolean is_active
        datetime created_at
        datetime updated_at
    }

    TENANTS_INSTITUTION_MEMBERSHIP {
        uuid id PK
        uuid institution_id FK
        uuid user_id FK
        string role
        string status
        boolean is_active
        boolean is_recruiter_visible
        uuid invited_by_id FK
        datetime joined_at
        datetime created_at
        datetime updated_at
    }

    TENANTS_INSTITUTION_INVITATION {
        uuid id PK
        uuid institution_id FK
        string email
        string role
        string status
        string token_hash UK
        uuid invited_by_id FK
        datetime expires_at
        datetime accepted_at
        datetime created_at
    }

    TENANTS_INSTITUTION ||--o{ TENANTS_INSTITUTION_MEMBERSHIP : "scopes"
    ACCOUNTS_USER ||--o{ TENANTS_INSTITUTION_MEMBERSHIP : "holds"
    ACCOUNTS_USER ||--o{ TENANTS_INSTITUTION_MEMBERSHIP : "invited_by"
    TENANTS_INSTITUTION ||--o{ TENANTS_INSTITUTION_INVITATION : "issues"
    ACCOUNTS_USER ||--o{ TENANTS_INSTITUTION_INVITATION : "invited_by"
```
