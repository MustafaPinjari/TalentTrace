# TalentTrace Load, Concurrency & PostgreSQL RLS Benchmark Report

## Test Environment

- Database: **PostgreSQL 16.15** (`127.0.0.1:5432`, database `talenttrace`, `ENABLE + FORCE ROW LEVEL SECURITY` active)
- Benchmark Script: `scripts/load_test.py` (`ThreadPoolExecutor`, `workers=8`, `total_requests=120`)
- Target Endpoints: `/api/v1/health/`, `/api/v1/health/ready/` (including PostgreSQL `SELECT 1` + `talenttrace_current_tenant_id` probe + Redis/Agent/Runner checks)

## Measured Results (`scripts/load_test.py`)

| Metric | Measured Value |
|---|---|
| Database Vendor | `postgresql` |
| Concurrent Workers | `8` |
| Total Requests | `120` |
| Total Duration | `0.863 s` |
| Throughput | `139.01 req/s` |
| Errors | `0` (`0.0%`) |
| Latency min / p50 / mean | `8.89 ms` / `27.47 ms` / `54.28 ms` |
| Latency p95 / p99 / max | `397.95 ms` / `477.54 ms` / `479.60 ms` |
| `EXPLAIN ANALYZE` (`badges_definition` RLS lookup) | `0.348 ms` |

> **Scope Note:** `p95`/`p99` tail includes synchronous TCP socket connect timeouts/refusals to unconfigured `agent-api` / `assessment-runner` / `redis` probes inside `/api/v1/health/ready/` when optional background daemons are offline.
