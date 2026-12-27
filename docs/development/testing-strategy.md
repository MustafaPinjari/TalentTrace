# Testing Strategy

All automated suites below were executed against the repository codebase. Live external provider integrations (`Docker`, `Redis`, `GitHub OAuth`, `SMTP`, and live `LLM_API_KEY` endpoints) are tested at their explicit service boundaries and unit-mocked where external daemons or secrets are absent locally.

## Observed Verification Commands & Latest Results

### 1. Core API (`services/core-api`)

Executed from `services/core-api` with `.venv\Scripts\python.exe`:

| Suite | Command | Observed Result |
|---|---|---|
| PostgreSQL 16 Full Test Suite (incl. `FORCE RLS` & Composite FKs) | `python manage.py test -v 1` | **PASS** (`72` tests ran, `0` failures, `0` skips against `test_talenttrace`) |
| Migration Drift Check | `python manage.py makemigrations --check --dry-run` | **PASS** (`No changes detected`) |
| SQLite Compatibility Suite (`postgres_rls` excluded) | `python manage.py test --settings=config.settings_test --exclude-tag=postgres_rls -v 1` | **PASS** (`72` tests discovered, `52` passed, `20` `postgres_rls` tests skipped) |

### 2. Assessment Runner (`services/assessment-runner`)

| Suite | Command | Observed Result |
|---|---|---|
| HMAC, Hardened Docker Command, Refusal Guard & AST Plagiarism | `python -m unittest discover -s tests -v` | **PASS** (`7` tests in `0.320s`) |

### 3. Agent API (`services/agent-api`)

| Suite | Command | Observed Result |
|---|---|---|
| LangGraph Orchestrator, Question Generation & Code Defense | `python -m unittest discover -s tests -v` | **PASS** (`7` tests in `7.254s`) |

### 4. Web (`apps/web`)

| Suite | Command | Observed Result |
|---|---|---|
| ESLint & TypeScript Next.js Production Build | `npm.cmd run lint` && `npm.cmd run build` | **PASS** (`0` errors) |
| Chrome Playwright E2E (Full Stack `:3000 -> :8000 -> :8001 -> :8002`) | `npx.cmd playwright test` | **PASS** (`9/9` E2E tests passed in `51.7s` against clean seeded E2E DB) |

### 5. Flutter Mobile (`apps/mobile`)

| Suite | Command | Observed Result |
|---|---|---|
| Dart Analyzer, Widget Tests & Web Compilation | `flutter analyze --no-pub` && `flutter test --no-pub` && `flutter build web --no-pub` | **PASS** (`0` analyzer issues, `4/4` widget tests passed, Web bundle built) |
