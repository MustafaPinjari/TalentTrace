# TalentTrace Observability Architecture

## 1. Cross-Service Request Tracing

- **`CorrelationIdMiddleware` (`services/core-api/ops/middleware.py`)**: Propagates incoming `X-Correlation-ID` (or mints UUIDv4) and W3C `traceparent` header across Core API HTTP responses, `agent-api` calls, and background jobs (`BackgroundJob.correlation_id`).
- **`agent-api` Middleware (`services/agent-api/app/main.py`)**: Echoes `X-Correlation-ID`, records request duration (`duration_ms`), and outputs structured JSON logs (`talenttrace.agent.http`).
- **`llm_provider.py`**: Logs per-call LLM provider, model, prompt/completion token counts, estimated USD cost, and retry telemetry cleanly without leaking `LLM_API_KEY`.

## 2. Structured Logs & Worker Telemetry

- Background workers log JSON lifecycle events (`job_enqueued`, `job_claimed`, `job_succeeded`, `job_scheduled_retry`, `job_dead_lettered`) with `job_id`, `worker_id`, `institution_id`, and `attempts`.

## 3. Metrics Endpoint

- `GET /api/v1/tenants/institutions/<uuid:institution_id>/ops/metrics/` (requires `ops.monitor.view` for TPO/University Admin):
  - Process uptime & HTTP request count / status breakdown (`2xx`, `4xx`, `5xx`).
  - Latency histogram (`le_10ms` through `le_2500ms`).
  - Tenant-scoped background queue depth (`queued`, `running`, `retrying`, `dead_letter`).
  - Practical assessment & integrity flag counts.
