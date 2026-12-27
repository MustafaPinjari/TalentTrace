"""FastAPI entrypoint for the isolated TalentTrace Assessment Runner service."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from app.ast_plagiarism import analyze_code_plagiarism
from app.config import get_runner_settings
from app.sandbox import execute_assessment_job, is_docker_available

app = FastAPI(
    title="TalentTrace Assessment Runner",
    version="0.1.0",
    description="HMAC-authenticated container sandbox execution and AST plagiarism service.",
)


class ExecuteJobRequest(BaseModel):
    envelope: dict[str, Any]
    files: dict[str, str] = Field(default_factory=dict)
    callback_url: str = ""


class PlagiarismAnalyzeRequest(BaseModel):
    target_code: str = ""
    prior_submissions: list[dict[str, str]] = Field(default_factory=list)
    reference_templates: list[dict[str, str]] = Field(default_factory=list)
    advisory_threshold: int = Field(default=75, ge=30, le=100)


@app.get("/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "service": "assessment-runner",
        "container_runtime_available": is_docker_available(),
        "isolation_mode": "docker_nocap_nonetwork" if is_docker_available() else "blocked_no_runtime",
    }


@app.get("/ready")
def ready() -> dict[str, Any]:
    cfg = get_runner_settings()
    docker_ok = is_docker_available()
    return {
        "ready": bool(cfg.signing_key),
        "container_runtime_available": docker_ok,
        "isolation_mode": "docker_nocap_nonetwork" if docker_ok else "blocked_no_runtime",
    }


@app.post("/api/v1/jobs/execute")
def execute_job(
    payload: ExecuteJobRequest,
    x_runner_signature: str = Header(default=""),
) -> dict[str, Any]:
    try:
        result, result_sig = execute_assessment_job(
            envelope=payload.envelope,
            signature=x_runner_signature,
            files=payload.files,
            callback_url=payload.callback_url,
        )
        return {"result": result, "signature": result_sig}
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/v1/plagiarism/analyze")
def analyze_plagiarism(
    payload: PlagiarismAnalyzeRequest,
    x_runner_signature: str = Header(default=""),
) -> dict[str, Any]:
    cfg = get_runner_settings()
    if x_runner_signature:
        from app.security import verify_envelope_signature

        if not verify_envelope_signature(
            payload.model_dump(), x_runner_signature, cfg.signing_key
        ):
            raise HTTPException(status_code=403, detail="Invalid plagiarism request signature.")
    return analyze_code_plagiarism(
        target_code=payload.target_code,
        prior_submissions=payload.prior_submissions,
        reference_templates=payload.reference_templates,
        advisory_threshold=payload.advisory_threshold,
    )
