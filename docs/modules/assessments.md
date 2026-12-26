# Practical Assessments Module

> **Status:** `SCAFFOLDED` (`services/core-api/assessments/` contains empty Django app boilerplate; `apps/mobile/lib/features/assessments/` contains `.gitkeep` only) and `DOCUMENTED_NOT_IMPLEMENTED` (`services/assessment-runner/` contains architecture notes and JSON schemas only, with no executable sandbox).

## Scope

- Django app: `services/core-api/assessments` (`SCAFFOLDED`)
- Execution runner spec: `services/assessment-runner/` (`DOCUMENTED_NOT_IMPLEMENTED`)
- Mobile folder: `apps/mobile/lib/features/assessments` (`SCAFFOLDED`)

## Planned Capabilities (`PLANNED`)

- Assign practical coding, debugging, or system verification tasks when claim confidence requires hands-on proof.
- Dispatch signed job envelopes (`assessment-job.schema.json`) to an isolated execution runner once security boundaries are verified.
- Persist sanitized test outcomes back into `competencies` verification state.
