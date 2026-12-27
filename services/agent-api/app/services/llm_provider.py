"""LLM provider abstraction with key hygiene diagnostics, schema validation, 429 retries, cost accounting, and fallback."""

from __future__ import annotations

import json
import logging
import time
from typing import Any

import httpx

from app.core.config import get_settings

logger = logging.getLogger("talenttrace.agent_api.llm")

_PLACEHOLDER_MARKERS = (
    "replace-with",
    "placeholder",
    "changeme",
    "your-api-key",
    "your_api_key",
    "example",
    "dummy",
    "sk-test-placeholder",
    "<",
    ">",
)


def _validate_required_keys(data: dict[str, Any], required_keys: list[str] | None) -> bool:
    if not required_keys:
        return True
    return all(k in data and data[k] is not None for k in required_keys)


def assess_api_key_hygiene(raw_key: str | None) -> tuple[bool, str]:
    """Validates non-empty credential without leaking key material."""
    cleaned = (raw_key or "").strip()
    if not cleaned:
        return False, "missing_api_key"
    if any(ch.isspace() for ch in cleaned):
        return False, "whitespace_in_api_key"
    lowered = cleaned.lower()
    for marker in _PLACEHOLDER_MARKERS:
        if marker in lowered:
            return False, f"placeholder_key_rejected:{marker}"
    if len(cleaned) < 12:
        return False, "api_key_too_short"
    return True, "valid_format"


class LLMProviderClient:
    """Routes structured reasoning to configured OpenAI-compatible LLM when credentials are valid,
    or falls back transparently to deterministic adapters with explicit diagnostics.
    """

    def __init__(self, timeout_seconds: float | None = None, max_retries: int | None = None) -> None:
        self.settings = get_settings()
        self.timeout_seconds = timeout_seconds or self.settings.llm_timeout_seconds
        self.max_retries = max_retries if max_retries is not None else self.settings.llm_max_retries
        self.last_usage: dict[str, Any] = {}
        self.last_error_code: str = ""
        self.last_error_detail: str = ""

    @property
    def is_live_configured(self) -> bool:
        ok, _reason = assess_api_key_hygiene(self.settings.llm_api_key)
        return ok

    @property
    def inference_mode(self) -> str:
        if not self.is_live_configured:
            return "deterministic_dev_adapter"
        if self.last_error_code.startswith("http_401") or self.last_error_code.startswith("http_403"):
            return "deterministic_dev_adapter"
        return "live_llm"

    @property
    def provider_metadata(self) -> dict[str, Any]:
        return {
            "provider": self.settings.llm_provider,
            "model": self.settings.llm_model,
            "prompt_version": self.settings.prompt_version,
            "inference_mode": self.inference_mode,
        }

    def provider_diagnostics(self) -> dict[str, Any]:
        """Returns non-secret diagnostics identifying credential health and 401/403/429 state."""
        key_valid, key_reason = assess_api_key_hygiene(self.settings.llm_api_key)
        return {
            "provider": self.settings.llm_provider,
            "base_url": self.settings.llm_base_url,
            "model": self.settings.llm_model,
            "prompt_version": self.settings.prompt_version,
            "key_configured": bool((self.settings.llm_api_key or "").strip()),
            "key_valid_format": key_valid,
            "key_diagnostic": key_reason,
            "inference_mode": self.inference_mode,
            "last_error_code": self.last_error_code or None,
            "last_error_detail": self.last_error_detail or None,
            "last_usage": self.last_usage or None,
        }

    def _compute_cost_usd(self, prompt_tokens: int, completion_tokens: int) -> float:
        p_cost = (prompt_tokens / 1000.0) * self.settings.llm_prompt_cost_per_1k_usd
        c_cost = (completion_tokens / 1000.0) * self.settings.llm_completion_cost_per_1k_usd
        return round(p_cost + c_cost, 6)

    def complete_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        required_keys: list[str] | None = None,
        correlation_id: str = "",
        http_client: httpx.Client | None = None,
    ) -> tuple[dict[str, Any] | None, str]:
        """Attempt structured JSON inference with retries, schema check, and usage/cost tracking."""
        t0 = time.monotonic()
        key_ok, key_reason = assess_api_key_hygiene(self.settings.llm_api_key)
        if not key_ok:
            self.last_error_code = key_reason
            self.last_error_detail = "Live LLM skipped because LLM_API_KEY is missing or a placeholder."
            self.last_usage = {
                **self.provider_metadata,
                "inference_mode": "deterministic_dev_adapter",
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "total_tokens": 0,
                "cost_usd": 0.0,
                "latency_ms": int((time.monotonic() - t0) * 1000),
                "correlation_id": correlation_id,
                "diagnostic": key_reason,
            }
            return None, "deterministic_dev_adapter"

        base = (self.settings.llm_base_url or "https://api.openai.com/v1").rstrip("/")
        endpoint = f"{base}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.settings.llm_api_key.strip()}",
            "Content-Type": "application/json",
        }
        if correlation_id:
            headers["X-Correlation-ID"] = correlation_id

        payload = {
            "model": self.settings.llm_model,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.1,
        }

        def _exec(client: httpx.Client) -> tuple[dict[str, Any] | None, str]:
            for attempt in range(self.max_retries + 1):
                try:
                    resp = client.post(endpoint, headers=headers, json=payload)
                    if resp.status_code == 429 and attempt < self.max_retries:
                        self.last_error_code = "http_429_rate_limited"
                        retry_after = float(resp.headers.get("Retry-After", "0.2") or 0.2)
                        time.sleep(min(retry_after, 1.5))
                        continue
                    resp.raise_for_status()
                    body = resp.json()
                    content = body["choices"][0]["message"]["content"]
                    parsed = json.loads(content)
                    if not isinstance(parsed, dict) or not _validate_required_keys(parsed, required_keys):
                        self.last_error_code = "schema_validation_failed"
                        self.last_error_detail = "LLM JSON lacked required schema keys."
                        logger.warning("LLM output failed schema validation correlation_id=%s", correlation_id)
                        break

                    usage = body.get("usage") or {}
                    p_tok = int(usage.get("prompt_tokens", 0) or 0)
                    c_tok = int(usage.get("completion_tokens", 0) or 0)
                    tot_tok = int(usage.get("total_tokens", p_tok + c_tok) or (p_tok + c_tok))
                    self.last_error_code = ""
                    self.last_error_detail = ""
                    self.last_usage = {
                        "provider": self.settings.llm_provider,
                        "model": body.get("model", self.settings.llm_model),
                        "prompt_version": self.settings.prompt_version,
                        "inference_mode": "live_llm",
                        "prompt_tokens": p_tok,
                        "completion_tokens": c_tok,
                        "total_tokens": tot_tok,
                        "cost_usd": self._compute_cost_usd(p_tok, c_tok),
                        "latency_ms": int((time.monotonic() - t0) * 1000),
                        "correlation_id": correlation_id,
                    }
                    return parsed, "live_llm"
                except httpx.HTTPStatusError as exc:
                    code = exc.response.status_code
                    self.last_error_code = f"http_{code}"
                    self.last_error_detail = f"Provider rejected inference with HTTP {code}."
                    logger.warning(
                        "LLM HTTP status=%s attempt=%s/%s correlation_id=%s",
                        code,
                        attempt + 1,
                        self.max_retries + 1,
                        correlation_id,
                    )
                    if code >= 500 and attempt < self.max_retries:
                        time.sleep(0.1 * (2**attempt))
                        continue
                    break
                except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError, json.JSONDecodeError) as exc:
                    self.last_error_code = exc.__class__.__name__
                    self.last_error_detail = "Inference transport or JSON parse error."
                    logger.warning(
                        "LLM inference error attempt=%s/%s correlation_id=%s err=%s",
                        attempt + 1,
                        self.max_retries + 1,
                        correlation_id,
                        exc.__class__.__name__,
                    )
                    if attempt < self.max_retries:
                        time.sleep(0.1 * (2**attempt))

            self.last_usage = {
                **self.provider_metadata,
                "inference_mode": "deterministic_dev_adapter",
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "total_tokens": 0,
                "cost_usd": 0.0,
                "latency_ms": int((time.monotonic() - t0) * 1000),
                "correlation_id": correlation_id,
                "fallback_reason": self.last_error_code or "fallback",
            }
            return None, "deterministic_dev_adapter"

        if http_client is not None:
            return _exec(http_client)
        with httpx.Client(timeout=self.timeout_seconds) as client:
            return _exec(client)


llm_provider = LLMProviderClient()
