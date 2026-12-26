"""Lightweight HTTP client for calling TalentTrace Agent API (FastAPI + LangGraph)."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

from django.conf import settings


def call_agent_endpoint(path: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    """POST JSON to agent-api; returns None if agent-api is unreachable."""
    base = settings.AGENT_API_BASE_URL.rstrip("/")
    url = f"{base}{path}"
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ValueError):
        return None
