# Database Overview

> **Status:** PostgreSQL configuration & `accounts.User` initial migration **Implemented**; domain entity tables (`tenants`, `students`, `evidence`, `competencies`, `placements`, `assessments`, `audit`) are **Planned**.

## Strategy

- **Primary Database Engine:** Locally installed **PostgreSQL** (`psycopg[binary]`).
- **ORM & Migrations:** Django ORM (`services/core-api`), configured with `AUTH_USER_MODEL = "accounts.User"` prior to the first migration.
- **No Docker Policy:** Local development connects directly to a locally installed PostgreSQL instance configured via environment variables in `services/core-api/.env`.

## Local PostgreSQL Setup

Create the development role and database using `psql` (as your local PostgreSQL superuser):

```sql
CREATE USER talenttrace WITH PASSWORD 'replace-with-local-password';
CREATE DATABASE talenttrace_dev OWNER talenttrace;
GRANT ALL PRIVILEGES ON DATABASE talenttrace_dev TO talenttrace;
```

Then configure `services/core-api/.env` from `services/core-api/.env.example` and run:

```bash
python manage.py migrate
```
