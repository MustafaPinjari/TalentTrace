# Deployment Architecture

> **Status:** Local native development **Implemented**; production deployment topology is **Proposed architecture**.

## Local Development Strategy (Current)

Per project rules, **Docker and Kubernetes are not used**:

- `apps/web`: Native Node.js (`npm run dev` / `npm run build` + `npm run start`)
- `apps/mobile`: Native Flutter toolchain (`flutter run`)
- `services/core-api`: Isolated Python `.venv` running Django (`manage.py runserver` / ASGI)
- `services/agent-api`: Isolated Python `.venv` running FastAPI (`uvicorn app.main:app`)
- PostgreSQL: Locally installed PostgreSQL server (no containerization)

## Proposed Production Topology (Future)

- **Edge / TLS Termination:** Managed reverse proxy terminating TLS and routing `/api/v1/*` to `core-api` and serving `apps/web`.
- **Stateless Application Processes:** `core-api` (Gunicorn/Uvicorn workers) and `agent-api` (Uvicorn workers) scaled independently with environment-injected secrets.
- **Managed PostgreSQL & Redis:** Isolated database network tier unreachable from public clients or `assessment-runner`.
- **Sandboxed Assessment Workers:** Dedicated isolated execution nodes with zero internal network reachability.
