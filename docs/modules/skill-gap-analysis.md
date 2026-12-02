# Skill-Gap Analysis Module

> **Status:** LangGraph `industry_intelligence` node and web `features/skills` folder are **In progress** (scaffolded); gap computation endpoints are **Planned**.

![Skill-Gap Analysis Workflow](../../assets/diagrams/skill-gap-analysis-workflow.svg)

## Scope

- Agent nodes: `industry_intelligence.py`, `competency_verification.py`
- Core data inputs: `competencies` + `placements` job requirements

## Planned Capabilities

- Normalize recruiter job descriptions and industry benchmarks into structured competency targets.
- Compare verified student proficiency levels against target role matrices.
- Surface missing, partial, or unverified skills ranked by hiring impact.
