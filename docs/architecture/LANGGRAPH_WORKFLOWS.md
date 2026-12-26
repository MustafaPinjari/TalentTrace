# LangGraph Orchestration Workflows

**Graph Definition:** [orchestrator.py](../../services/agent-api/app/graphs/orchestrator.py)  
**Shared State:** [state.py](../../services/agent-api/app/graphs/state.py) (`AgentOrchestrationState`)

---

## 1. Conditional Routing Topology

Instead of running all agents sequentially on every request, `build_workflow()` uses LangGraph `add_conditional_edges` driven by `workflow_goal`:

```mermaid
flowchart TD
    Start((START)) --> Router{workflow_goal?}
    Router -->|analyze_evidence / full_pipeline| Ev[evidence_intelligence]
    Router -->|analyze_job / skill_gap| Ind[industry_intelligence]
    Router -->|advisory_shortlist| Gap[skill_gap_analysis]

    Ev --> Comp[competency_verification]
    Comp -->|analyze_evidence| Gov[governance]
    Comp -->|full_pipeline| Ind

    Ind -->|analyze_job| Gov
    Ind -->|skill_gap / full_pipeline| Gap

    Gap -->|advisory_shortlist| Place[placement_operations]
    Gap -->|skill_gap / full_pipeline| Learn[learning_path]

    Learn -->|skill_gap| Gov
    Learn -->|full_pipeline| Place
    Place --> Gov
    Gov --> Done((END))
```

## 2. Checkpointing & Tracing

- Every node appends its name to `execution_trace` so callers (`core-api` and `agent-api` tests) can verify exact graph paths traversed.
- Two compiled instances are exposed: stateless `orchestrator_graph` (per-request synchronous/API invocation) and `checkpointed_orchestrator_graph` backed by LangGraph `MemorySaver` (`configurable.thread_id`) for multi-step stateful resume.
- Pydantic v2 schemas in [orchestration.py](../../services/agent-api/app/schemas/orchestration.py) validate structured node outputs before serialization.
