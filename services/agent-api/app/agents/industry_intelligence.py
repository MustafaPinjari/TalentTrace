import re

from app.graphs.state import AgentOrchestrationState
from app.schemas.orchestration import IndustryIntelligenceOutput
from app.services.llm_provider import llm_provider

ROLE_BENCHMARKS: dict[str, list[str]] = {
    "backend": ["Python", "Django", "PostgreSQL", "System Design", "Testing"],
    "frontend": ["TypeScript", "React", "Next.js", "Testing", "CSS"],
    "fullstack": ["TypeScript", "React", "Python", "PostgreSQL", "Testing"],
    "mobile": ["Flutter", "Dart", "REST APIs", "Testing"],
    "data": ["Python", "SQL", "PostgreSQL", "Data Modeling", "Testing"],
}

JD_SKILL_CATALOG: dict[str, str] = {
    "python": "Python",
    "django": "Django",
    "fastapi": "FastAPI",
    "postgresql": "PostgreSQL",
    "sql": "SQL",
    "typescript": "TypeScript",
    "react": "React",
    "next.js": "Next.js",
    "flutter": "Flutter",
    "system design": "System Design",
    "testing": "Testing",
    "rbac": "RBAC",
    "redis": "Redis",
    "rabbitmq": "RabbitMQ",
}


def industry_intelligence_node(
    state: AgentOrchestrationState,
) -> AgentOrchestrationState:
    """Agent 3: Extracts and normalizes required skills from JDs and target roles."""
    target_role = (state.get("target_role") or "Backend Software Engineer").strip()
    explicit_required = [s.strip() for s in state.get("required_skills", []) if s.strip()]
    jd_text = (state.get("job_description") or "").strip()

    llm_data, mode = llm_provider.complete_json(
        system_prompt=(
            "Analyze the role title and job description. Return JSON with keys: "
            "extracted_skills (list of normalized technical competencies) and demand_summary."
        ),
        user_prompt=f"Role: {target_role}\nDescription: {jd_text}\nExplicit: {explicit_required}",
    )

    if llm_data and llm_data.get("extracted_skills"):
        extracted = list(dict.fromkeys([*explicit_required, *llm_data["extracted_skills"]]))
        summary = str(llm_data.get("demand_summary", ""))
    elif explicit_required:
        extracted = explicit_required
        summary = f"Normalized {len(extracted)} explicit role requirement(s) for {target_role}."
    else:
        combined = f"{target_role} {jd_text}".lower()
        found = [
            canonical
            for kw, canonical in JD_SKILL_CATALOG.items()
            if re.search(rf"\b{re.escape(kw)}\b", combined)
        ]
        if not found:
            for key, defaults in ROLE_BENCHMARKS.items():
                if key in target_role.lower():
                    found = list(defaults)
                    break
        extracted = found or list(ROLE_BENCHMARKS["backend"])
        summary = f"Normalized {len(extracted)} competency benchmark(s) for {target_role} ({mode})."

    output = IndustryIntelligenceOutput(
        role_title=target_role,
        extracted_skills=extracted,
        demand_summary=summary,
        inference_mode=mode,
    )

    trace = list(state.get("execution_trace", []))
    trace.append("industry_intelligence")
    return {
        "required_skills": extracted,
        "industry_benchmarks": output.model_dump(),
        "inference_mode": mode,
        "execution_trace": trace,
    }
