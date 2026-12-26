# Deployment Architecture

> **Status:** Local native development scaffolds are runnable (`SCAFFOLDED` / `IMPLEMENTED_AND_TESTED` on SQLite tests); host PostgreSQL 16 integration is `IMPLEMENTED_NOT_FULLY_VERIFIED`; production deployment topology is `PLANNED`.

## Local Development Strategy (Current)

Per project rules, **Docker and Kubernetes are not used**:

- `apps/web` (`SCAFFOLDED`): Native Node.js (`npm run dev` / `npm run build` + `npm run start`)
- `apps/mobile` (`SCAFFOLDED`): Native Flutter toolchain (`flutter run`)
- `services/core-api`: Isolated Python `.venv` running Django (`manage.py runserver` / ASGI)
- `services/agent-api` (`SCAFFOLDED`): Isolated Python `.venv` running FastAPI (`uvicorn app.main:app`)
- PostgreSQL 16 (`IMPLEMENTED_NOT_FULLY_VERIFIED`): Locally installed PostgreSQL server (no containerization); requires local `talenttrace` role and `talenttrace_dev` database creation

## Planned Production Topology (`PLANNED`)

- **Edge / TLS Termination:** Managed reverse proxy terminating TLS, enforcing HTTPS/HSTS/secure cookies, and routing `/api/v1/*` to `core-api` and serving `apps/web`.
- **Stateless Application Processes:** `core-api` (Gunicorn/Uvicorn workers) and `agent-api` (Uvicorn workers) scaled independently with environment-injected secrets.
- **Managed PostgreSQL & Redis:** Isolated database network tier unreachable from public clients or `assessment-runner`, with PostgreSQL Row-Level Security (`PLANNED`).
- **Sandboxed Assessment Workers (`DOCUMENTED_NOT_IMPLEMENTED`):** Dedicated isolated execution nodes with zero internal network reachability.
