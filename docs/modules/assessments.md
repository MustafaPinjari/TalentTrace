# Practical Assessments Module

> **Status:** Django `assessments` app scaffolded (**In progress**); `services/assessment-runner` is **Proposed architecture** (contracts & threat model only).

## Scope

- Django app: `services/core-api/assessments`
- Execution runner spec: `services/assessment-runner/`
- Mobile folder: `apps/mobile/lib/features/assessments`

## Planned Capabilities

- Assign practical coding, debugging, or system verification tasks when claim confidence requires hands-on proof.
- Dispatch signed job envelopes (`assessment-job.schema.json`) to an isolated execution runner once security boundaries are verified.
- Persist sanitized test outcomes back into `competencies` verification state.
