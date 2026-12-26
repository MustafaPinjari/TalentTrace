# Assessment Sandbox Architecture Design

**Status:** `DOCUMENTED_NOT_IMPLEMENTED` (execution runner) · `IMPLEMENTED_AND_TESTED` (`PracticalAssessment`, `AssessmentQuestion`, `AssessmentAttempt` manual review)

---

## 1. Security Boundary Principle

Untrusted student code **must never execute inside the Django Core API process, virtual environment, or host shell**. All live practical submissions (`AssessmentAttempt`) default to `execution_mode = "manual_review"` scored by a `tp_officer` until `services/assessment-runner` is deployed in an isolated OS/microVM sandbox.

## 2. Planned Isolated Execution Design

- **Transport:** One-way asynchronous job dispatch (`core-api` -> RabbitMQ -> isolated runner -> signed callback / Core API ingestion).
- **Isolation Controls:** Ephemeral unprivileged container/microVM, read-only root filesystem, strict CPU/RAM/wall-clock cgroups (`--memory=256m --cpus=0.5 --timeout=10s`), disabled outbound network (`--network=none`), and clean stdout/stderr truncation.
- **Contracts:** Typed JSON request/result specifications remain maintained under `services/assessment-runner/contracts/`.
