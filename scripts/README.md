# TalentTrace Utility Scripts (`scripts/`)

Windows batch launchers and helper scripts for running TalentTrace locally without Docker or Kubernetes.

## Available Launchers

| Script | Purpose |
|---|---|
| `scripts\start-demo.bat` | One-click launch in local SQLite mode (`config.settings_test`) with auto-seeded demo accounts + `agent-api` + `web`. |
| `scripts\start-all.bat` | Launches `core-api` (`:8000`), `agent-api` (`:8001`), and `web` (`:3000`) in separate terminal windows. Pass `--sqlite` to run `core-api` with `config.settings_test` instead of PostgreSQL. |
| `scripts\run-core-api.bat` | Auto-creates `.env` from `.env.example` if missing, runs `manage.py check`, `manage.py migrate`, and starts Django on port `8000`. Supports `--sqlite` for explicit SQLite test mode. |
| `scripts\run-agent-api.bat` | Auto-creates `.env` from `.env.example` if missing and starts FastAPI + Uvicorn on port `8001`. |
| `scripts\run-web.bat` | Auto-creates `.env.local` from `.env.example` if missing and starts Next.js (`npm.cmd run dev`) on port `3000`. |
| `scripts\run-mobile.bat` | Runs `flutter pub get` and `flutter run` in `apps/mobile`. |
| `scripts\run-tests.bat` | Runs Core API checks/OpenAPI validation/tests (`config.settings_test`), Agent API `unittest`, and Web ESLint. |
