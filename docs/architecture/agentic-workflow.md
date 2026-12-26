# Agentic Workflow Architecture

> **Status:** `SCAFFOLDED` — `services/agent-api` compiles a six-node LangGraph `StateGraph` and passes 4 structural/health tests, but **no functional AI agents, LLM calls, prompt templates, evidence processing, competency scoring, or `core-api` integration exist yet** (`PLANNED`).

![Multi-Agent Architecture](../../assets/architecture/multi-agent-architecture.svg)

## Single Orchestrated Graph Design (`SCAFFOLDED`)

TalentTrace intentionally models its six logical agent roles as specialized nodes within one compiled LangGraph `StateGraph` (`services/agent-api/app/graphs/orchestrator.py`) operating over a shared `AgentOrchestrationState` (`app/graphs/state.py`):

| Node | Module | Current Behavior (`SCAFFOLDED`) | Future Responsibility (`PLANNED`) |
|---|---|---|---|
| `evidence_intelligence` | `app/agents/evidence_intelligence.py` | Returns static `{"status": "scaffolded", "node": "evidence_intelligence"}` | Parse submitted repositories, docs, and certificates to extract skill signals |
| `industry_intelligence` | `app/agents/industry_intelligence.py` | Returns static `{"status": "scaffolded", "node": "industry_intelligence"}` | Normalize recruiter job descriptions and industry competency benchmarks |
| `competency_verification` | `app/agents/competency_verification.py` | Returns static `{"status": "scaffolded", "advisory_only": True}` | Cross-check claimed skills against evidence signals and assessment outcomes |
| `learning_path` | `app/agents/learning_path.py` | Passes through `state.get("learning_path", [])` | Generate prioritized upskilling milestones for identified skill gaps |
| `placement_operations` | `app/agents/placement_operations.py` | Returns static `{"status": "scaffolded", "advisory_only": True}` | Rank candidate drive fit with inspectable explanations |
| `governance` | `app/agents/governance.py` | Sets `requires_human_approval = True` and `final_decision_authority = "human_placement_officer"` | Run bias/policy checks and enforce human-approval metadata |

`app/prompts/`, `app/tools/`, and `app/services/` currently contain `.gitkeep` placeholders only, and `orchestrator_graph` is not yet invoked by `services/core-api` or any external LLM provider.

## Non-Negotiable Decision Guardrail

No agent node is permitted to finalize student eligibility or placement outcomes. All future AI outputs must be returned to `services/core-api` strictly as advisory inputs requiring explicit human approval.
