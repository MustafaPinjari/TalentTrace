# TalentTrace Utility Scripts (`scripts/`)

Windows startup orchestration and maintenance scripts for running TalentTrace locally without Docker or Kubernetes.

## Primary Single-Terminal Startup

Run the master script in the repository root (`start-talenttrace.bat`):

```cmd
start-talenttrace.bat
```

Backed by `scripts\orchestrator.ps1`, this single terminal checks PostgreSQL 16 connectivity (`config.settings`), runs migrations + demo seeding, launches **Core API** (`:8000`), **Agent API** (`:8001`), **Assessment Runner** (`:8002`), **Background Worker**, and **Next.js Web** (`:3000`), streams prefixed logs, monitors service health, and terminates all child process trees cleanly on `CTRL+C`.

## Retained Maintenance & Test Scripts

| Script | Purpose |
|---|---|
| `start-talenttrace.bat` (repo root) | **Only normal development startup script.** Starts all required services in one terminal with PostgreSQL 16 and stops everything on `CTRL+C`. |
| `scripts\setup-postgres.bat` | One-time interactive PostgreSQL role/database setup helper (`scripts\setup-postgres.sql`). |
| `scripts\run-tests.bat` | Automated backend/agent/web lint & test runner. |
| `scripts\load_test.py` | Concurrency benchmark & PostgreSQL `EXPLAIN ANALYZE` script. |
