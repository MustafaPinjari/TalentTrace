# Troubleshooting Guide

## Windows PowerShell Blocks `npm` / `npx` (`AuthorizationManager check failed`)

If PowerShell blocks `npm.ps1` or `npx.ps1` due to execution policy, invoke the `.cmd` wrappers directly:

```powershell
npx.cmd --version
npm.cmd run build
```

## Django `OperationalError: password authentication failed for user "talenttrace"`

Ensure local PostgreSQL is running on port `5432`, create the `talenttrace` role and `talenttrace_dev` database (see `docs/database/database-overview.md`), and verify `services/core-api/.env` matches those credentials.

## Flutter Android Emulator Cannot Reach Localhost APIs

Android emulators map the host machine's `localhost` to `10.0.2.2`. The mobile app defaults to `http://10.0.2.2:8000/api/v1` and `http://10.0.2.2:8001/api/v1` (see `apps/mobile/.env.example`). Use `--dart-define` when testing on physical devices over LAN.

## Python Package Conflicts Between Services

Never share a single Python virtual environment between `services/core-api` and `services/agent-api`. Always activate the service-specific `.venv` inside each service directory.
