# TalentTrace Assessment Runner (`services/assessment-runner`)

> **Status:** Planned / Architectural Specification Only — No arbitrary code execution is implemented at this stage.

## Purpose

`services/assessment-runner` is the future isolated execution service responsible for running practical competency assessments (coding challenges, debugging tasks, repository evaluation checks, and automated test suites) submitted by students.

## Why Isolation Matters

Because practical assessments execute untrusted candidate code, this service must remain strictly separated from:
- `services/core-api` (system-of-record PostgreSQL database and tenant data)
- `services/agent-api` (LLM credentials, orchestration state, and internal APIs)

Security boundaries and sandboxing guarantees must be finalized and verified before any execution handler is implemented. See [ARCHITECTURE.md](./ARCHITECTURE.md) and [assessment-sandbox-security.md](../../docs/security/assessment-sandbox-security.md).

## Planned Responsibilities

1. Accept signed assessment job requests from `services/core-api`.
2. Provision an ephemeral, resource-bounded execution sandbox (no network egress, strict CPU/RAM/disk/PID/time quotas).
3. Run deterministic test harnesses against candidate artifacts.
4. Return structured execution results (exit status, test pass/fail summary, resource metrics, sanitized stdout/stderr) via contract callbacks.
5. Destroy all ephemeral execution state immediately after completion.

## Interface Contracts

See [`contracts/`](./contracts/) for the proposed request/result payload schemas.
