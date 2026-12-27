"""LLM provider abstraction with timeout, 429/outage retries, and honest deterministic fallback."""

from __future__ import annotations

import json
import time
from typing import Any

import httpx

from app.core.config import get_settings


class LLMProviderClient:
    """Routes structured reasoning to configured LLM when credentials exist,
    or returns None so agents run clearly labeled deterministic dev adapters.
    """

    def __init__(self, timeout_seconds: float = 10.0, max_retries: int = 2) -> None:
        self.settings = get_settings()
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries

    @property
    def is_live_configured(self) -> bool:
        return bool((self.settings.llm_api_key or "").strip())

    @property
    def inference_mode(self) -> str:
        return "live_llm" if self.is_live_configured else "deterministic_dev_adapter"

    @property
    def provider_metadata(self) -> dict[str, str]:
        return {
            "provider": self.settings.llm_provider,
            "model": self.settings.llm_model,
            "prompt_version": self.settings.prompt_version,
            "inference_mode": self.inference_mode,
        }

    def complete_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
    ) -> tuple[dict[str, Any] | None, str]:
        """Attempt structured JSON inference with retries and 429/5xx handling."""
        if not self.is_live_configured:
            return None, "deterministic_dev_adapter"

        base = (self.settings.llm_base_url or "https://api.openai.com/v1").rstrip("/")
        endpoint = f"{base}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.settings.llm_api_key.strip()}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.settings.llm_model,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.1,
        }

        for attempt in range(self.max_retries + 1):
            try:
                with httpx.Client(timeout=self.timeout_seconds) as client:
                    resp = client.post(endpoint, headers=headers, json=payload)
                    if resp.status_code == 429 and attempt < self.max_retries:
                        retry_after = float(resp.headers.get("Retry-After", "0.5") or 0.5)
                        time.sleep(min(retry_after, 2.0))
                        continue
                    resp.raise_for_status()
                    body = resp.json()
                    content = body["choices"][0]["message"]["content"]
                    parsed = json.loads(content)
                    if isinstance(parsed, dict):
                        return parsed, "live_llm"
            except (httpx.HTTPError, KeyError, IndexError, ValueError, json.JSONDecodeError):
                if attempt < self.max_retries:
                    time.sleep(0.25 * (2**attempt))

        return None, "deterministic_dev_adapter"


llm_provider = LLMProviderClient()
