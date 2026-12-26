import re

from app.graphs.state import AgentOrchestrationState

KNOWN_KEYWORDS: dict[str, str] = {
    "python": "Python",
    "django": "Django",
    "fastapi": "FastAPI",
    "postgresql": "PostgreSQL",
    "typescript": "TypeScript",
    "react": "React",
    "next.js": "Next.js",
    "flutter": "Flutter",
    "docker": "Docker",
    "testing": "Testing",
    "system design": "System Design",
    "rbac": "RBAC",
    "sql": "SQL",
}


def evidence_intelligence_node(
    state: AgentOrchestrationState,
) -> AgentOrchestrationState:
    """Extract structured skill signals from submitted artifact title, summary, and URI."""
    summary = (state.get("evidence_summary") or "").lower()
    title = (state.get("evidence_title") or "").lower()
    url = (state.get("evidence_url") or "").strip()
    claimed = [s.strip() for s in state.get("claimed_skills", []) if s.strip()]

    text_blob = f"{title} {summary}"
    extracted = [
        canonical
        for kw, canonical in KNOWN_KEYWORDS.items()
        if re.search(rf"\b{re.escape(kw)}\b", text_blob)
    ]
    merged = list(dict.fromkeys([*claimed, *extracted]))

    confidence = 40
    if url:
        confidence += 25
    if len(summary) >= 40:
        confidence += 15
    if extracted:
        confidence += 10

    return {
        "evidence_signals": {
            "node": "evidence_intelligence",
            "detected_signals": merged,
            "has_source_uri": bool(url),
            "suggested_confidence": min(95, confidence),
            "summary": (
                f"Extracted {len(merged)} technical signal(s) from "
                f"{state.get('evidence_kind', 'artifact')} metadata."
            ),
        }
    }
