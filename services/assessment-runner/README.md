# TalentTrace Assessment Runner (`services/assessment-runner`)

Isolated practical assessment execution service implementing signed job verification, resource-bounded sandboxed execution contracts, AST structural similarity checks, and output sanitization.

## Security Boundaries & Runtime Reality

Because candidate submissions represent untrusted code:
1. `services/assessment-runner` holds zero PostgreSQL/SQLite credentials and communicates exclusively over HTTP with `services/core-api` using HMAC-SHA256 signed envelopes (`X-Runner-Signature`, timestamp window validation, and replay-nonce rejection).
2. **Strict Container Isolation Boundary:** Live execution invokes a hardened container runtime (`docker run --network=none --read-only --cap-drop=ALL --security-opt=no-new-privileges --user=65534:65534 --pids-limit=32 --memory=256m --cpus=0.5`) with an ephemeral scratch `tmpfs` and sanitized `stdout`/`stderr`.
3. **Explicit Refusal Without Host Fallback:** If `docker` is absent on the host (as verified on the local Windows workstation where no Docker daemon is installed), live container execution returns a deterministic `runner_error` refusal rather than unsafely executing untrusted code via host subprocesses. Container flags and security behavior are unit-tested (`services/assessment-runner/tests/test_runner.py`).

## Endpoints

- `GET /health` — Reports runner status and live container runtime availability (`docker_available`).
- `POST /api/v1/jobs/execute` — Verifies HMAC-SHA256 job signature + expiry, runs container execution when Docker is present (or returns explicit security refusal otherwise), and returns sanitized `AssessmentResultEnvelope`.
- `POST /api/v1/plagiarism/ast-python` — Structural Python AST similarity analyzer checking normalized control-flow and expression shapes alongside pairwise repository tokens.

## Local Execution & Verification

```powershell
cd services\assessment-runner
.venv\Scripts\python.exe -m unittest discover -s tests -v
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8002
```
