# Skill-Gap Analysis Module

> **Status:** `SCAFFOLDED` — `services/agent-api/app/agents/industry_intelligence.py` returns a static placeholder dict and `apps/web/src/features/skills/` contains `.gitkeep` only. No JD normalization, skill-gap matrix computation, or API endpoints exist yet (`PLANNED`).

![Skill-Gap Analysis Workflow](../../assets/diagrams/skill-gap-analysis-workflow.svg)

## Scope

- Agent nodes: `industry_intelligence.py`, `competency_verification.py` (`SCAFFOLDED`)
- Core data inputs: `competencies` + `placements` job requirements (`PLANNED`)

## Planned Capabilities (`PLANNED`)

- Normalize recruiter job descriptions and industry benchmarks into structured competency targets.
- Compare verified student proficiency levels against target role matrices.
- Surface missing, partial, or unverified skills ranked by hiring impact.
