"""Cryptographic envelope signing, schema validation, and output sanitization."""

from __future__ import annotations

import hashlib
import hmac
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

CONTRACTS_DIR = Path(__file__).resolve().parent.parent / "contracts"
_ANSI_RE = re.compile(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])")
_SECRET_HINT_RE = re.compile(
    r"(POSTGRES_PASSWORD|DJANGO_SECRET_KEY|TALENTTRACE_RLS_SIGNING_KEY|GITHUB_CLIENT_SECRET|LLM_API_KEY)\s*=\s*\S+",
    re.IGNORECASE,
)


def _load_schema(filename: str) -> dict[str, Any]:
    with (CONTRACTS_DIR / filename).open("r", encoding="utf-8") as handle:
        return json.load(handle)


JOB_SCHEMA = _load_schema("assessment-job.schema.json")
RESULT_SCHEMA = _load_schema("assessment-result.schema.json")
JOB_VALIDATOR = Draft202012Validator(JOB_SCHEMA, format_checker=FormatChecker())
RESULT_VALIDATOR = Draft202012Validator(RESULT_SCHEMA, format_checker=FormatChecker())


def canonical_json(payload: dict[str, Any]) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")


def sign_envelope(payload: dict[str, Any], signing_key: str) -> str:
    return hmac.new(
        signing_key.encode("utf-8"),
        canonical_json(payload),
        hashlib.sha256,
    ).hexdigest()


def verify_envelope_signature(
    payload: dict[str, Any], signature: str, signing_key: str
) -> bool:
    if not signature or not signing_key:
        return False
    expected = sign_envelope(payload, signing_key)
    return hmac.compare_digest(expected, signature.strip().lower())


def parse_iso_utc(raw: str) -> datetime:
    normalized = raw.replace("Z", "+00:00")
    dt = datetime.fromisoformat(normalized)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def validate_job_envelope(
    envelope: dict[str, Any],
    *,
    signature: str,
    signing_key: str,
    clock_skew_seconds: int = 300,
) -> tuple[bool, str]:
    """Validates HMAC signature, JSON schema contract, TTL expiry, and network_enabled=false."""
    if not verify_envelope_signature(envelope, signature, signing_key):
        return False, "Invalid or missing HMAC job signature."

    errors = sorted(JOB_VALIDATOR.iter_errors(envelope), key=lambda e: e.path)
    if errors:
        return False, f"Job schema validation failed: {errors[0].message}"

    try:
        issued = parse_iso_utc(envelope["issued_at"])
        expires = parse_iso_utc(envelope["expires_at"])
    except (ValueError, KeyError, TypeError):
        return False, "Invalid issued_at or expires_at timestamp."

    now = datetime.now(timezone.utc)
    if (issued - now).total_seconds() > clock_skew_seconds:
        return False, "Job issued_at is too far in the future."
    if expires <= now:
        return False, "Job envelope has expired."

    limits = envelope.get("limits", {})
    if limits.get("network_enabled") is not False:
        return False, "Sandbox network_enabled must strictly remain false."

    return True, ""


def validate_result_envelope(envelope: dict[str, Any]) -> tuple[bool, str]:
    errors = sorted(RESULT_VALIDATOR.iter_errors(envelope), key=lambda e: e.path)
    if errors:
        return False, f"Result schema validation failed: {errors[0].message}"
    return True, ""


def sanitize_output(raw_text: str, max_bytes: int = 8192) -> str:
    """Strips ANSI codes, control characters, potential secrets, and bounds size."""
    cleaned = _ANSI_RE.sub("", raw_text or "")
    cleaned = _SECRET_HINT_RE.sub(r"\1=[REDACTED]", cleaned)
    cleaned = "".join(
        ch for ch in cleaned if ch in ("\n", "\r", "\t") or ord(ch) >= 32
    )
    encoded = cleaned.encode("utf-8")[:max_bytes]
    return encoded.decode("utf-8", errors="ignore")
