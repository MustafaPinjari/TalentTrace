import json
import logging
import time
import uuid

from fastapi import FastAPI, Request

from app.api.routes import router
from app.core.config import get_settings

settings = get_settings()
logger = logging.getLogger("talenttrace.agent_api")

app = FastAPI(
    title=settings.app_name,
    description=(
        "LangGraph multi-agent orchestration service for TalentTrace. "
        "Provides advisory intelligence only; final student eligibility decisions "
        "require human placement officer approval."
    ),
    version="0.2.0",
)


@app.middleware("http")
async def correlation_and_structured_logging(request: Request, call_next):
    corr_id = request.headers.get("X-Correlation-ID") or str(uuid.uuid4())
    request.state.correlation_id = corr_id
    t0 = time.monotonic()
    response = await call_next(request)
    duration_ms = round((time.monotonic() - t0) * 1000, 2)
    response.headers["X-Correlation-ID"] = corr_id
    logger.info(
        json.dumps(
            {
                "service": "agent-api",
                "correlation_id": corr_id,
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": duration_ms,
            }
        )
    )
    return response


app.include_router(router)
