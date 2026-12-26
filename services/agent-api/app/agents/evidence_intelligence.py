import re

from app.graphs.state import AgentOrchestrationState
from app.schemas.orchestration import EvidenceAssessmentOutput
from app.services.llm_provider import llm_provider

KNOWN_KEYWORDS: dict[str, str] = {
    "python": "Python",
    "django": "Django",
    "fastapi": "FastAPI",
    "postgresql": "PostgreSQL",
    "postgres": "PostgreSQL",
    "typescript": "TypeScript",
    "react": "React",
    "next.js": "Next.js",
    "flutter": "Flutter",
    "langgraph": "LangGraph",
    "docker": "Docker",
    "testing": "Testing",
    "system design": "System Design",
    "rbac": "RBAC",
    "sql": "SQL",
    "redis": "Redis",
    "git": "Git",
}


def evidence_intelligence_node(
    state: AgentOrchestrationState,
) -> AgentOrchestrationState:
    """Agent 1: Extracts structured signals, evaluates quality, and flags missing metadata."""
    summary = (state.get("evidence_summary") or "").strip()
    title = (state.get("evidence_title") or "").strip()
    url = (state.get("evidence_url") or "").strip()
    claimed = [s.strip() for s in state.get("claimed_skills", []) if s.strip()]

    llm_data, mode = llm_provider.complete_json(
        system_prompt=(
            "Extract verifiable engineering skills, missing metadata, and advisory quality "
            "assessment as JSON with keys: detected_signals, missing_metadata, suggested_confidence, summary."
        ),
        user_prompt=f"Title: {title}\nKind: {state.get('evidence_kind', 'repository')}\nURL: {url}\nSummary: {summary}\nClaimed: {claimed}",
    )

    if llm_data:
        merged = list(dict.fromkeys([*claimed, *llm_data.get("detected_signals", [])]))
        missing = list(llm_data.get("missing_metadata", []))
        confidence = max(10, min(95, int(llm_data.get("suggested_confidence", 60))))
        narrative = str(llm_data.get("summary", ""))
    else:
        text_blob = f"{title.lower()} {summary.lower()}"
        extracted = [
            canonical
            for kw, canonical in KNOWN_KEYWORDS.items()
            if re.search(rf"\b{re.escape(kw)}\b", text_blob)
        ]
        merged = list(dict.fromkeys([*claimed, *extracted]))

        missing: list[str] = []
        if not url:
            missing.append("No source repository URI or verification document link attached.")
        if len(summary) < 40:
            missing.append("Technical description is brief (<40 characters).")
        if not claimed:
            missing.append("No explicit target skills declared.")

        confidence = 35
        if url:
            confidence += 25
        if len(summary) >= 40:
            confidence += 15
        if extracted:
            confidence += 15
        confidence = min(95, confidence)
        narrative = (
            f"Extracted {len(merged)} technical signal(s) from "
            f"{state.get('evidence_kind', 'artifact')} metadata ({mode})."
        )

    quality = "high" if confidence >= 75 else "moderate" if confidence >= 55 else "low"
    recommended_action = (
        "verify_candidate"
        if quality == "high" and not missing
        else "request_details"
        if len(missing) >= 2
        else "manual_review"
    )

    output = EvidenceAssessmentOutput(
        detected_signals=merged,
        has_source_uri=bool(url),
        quality_tier=quality,
        missing_metadata=missing,
        suggested_confidence=confidence,
        recommended_action=recommended_action,
        summary=narrative,
        inference_mode=mode,
    )

    trace = list(state.get("execution_trace", []))
    trace.append("evidence_intelligence")
    return {
        "evidence_signals": output.model_dump(),
        "inference_mode": mode,
        "execution_trace": trace,
    }
