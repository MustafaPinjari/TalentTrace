"""Phase 9 secret validation and rotation generator (never prints or overwrites .env)."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import sys

INSECURE_PATTERNS = (
    "django-insecure",
    "replace-in-local-env",
    "replace-with",
    "changeme",
    "placeholder",
    "test-key",
    "secret123",
    "DemoPassword",
)


def validate_secret_strength(name: str, value: str, *, min_len: int = 32) -> dict[str, object]:
    cleaned = (value or "").strip()
    if not cleaned:
        return {"name": name, "ok": False, "reason": "missing_or_empty"}
    if len(cleaned) < min_len:
        return {"name": name, "ok": False, "reason": f"length_below_{min_len}"}
    lowered = cleaned.lower()
    for pat in INSECURE_PATTERNS:
        if pat.lower() in lowered:
            return {"name": name, "ok": False, "reason": f"insecure_pattern:{pat}"}
    return {
        "name": name,
        "ok": True,
        "length": len(cleaned),
        "fingerprint": hashlib.sha256(cleaned.encode("utf-8")).hexdigest()[:12],
    }


def generate_rotated_bundle() -> dict[str, str]:
    """Generates fresh cryptographic secrets without exposing them to logs."""
    return {
        "DJANGO_SECRET_KEY": secrets.token_urlsafe(48),
        "TALENTTRACE_RLS_SIGNING_KEY": secrets.token_hex(32),
        "ASSESSMENT_RUNNER_SIGNING_KEY": secrets.token_hex(32),
        "INTEGRATIONS_TOKEN_ENCRYPTION_KEY": secrets.token_urlsafe(32),
    }


def audit_environment(env_map: dict[str, str]) -> dict[str, object]:
    checks = [
        validate_secret_strength("DJANGO_SECRET_KEY", env_map.get("DJANGO_SECRET_KEY", ""), min_len=32),
        validate_secret_strength("TALENTTRACE_RLS_SIGNING_KEY", env_map.get("TALENTTRACE_RLS_SIGNING_KEY", ""), min_len=32),
        validate_secret_strength("ASSESSMENT_RUNNER_SIGNING_KEY", env_map.get("ASSESSMENT_RUNNER_SIGNING_KEY", ""), min_len=32),
        validate_secret_strength("POSTGRES_PASSWORD", env_map.get("POSTGRES_PASSWORD", ""), min_len=16),
    ]
    return {
        "all_passed": all(bool(item["ok"]) for item in checks),
        "checks": checks,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate or prepare secret rotation without touching .env.")
    parser.add_argument("--check-current", action="store_true", help="Audit current process/dotenv secret strength.")
    parser.add_argument("--write-overlay", default="", help="Write a fresh 0600-style rotated secret overlay file.")
    args = parser.parse_args()

    if args.write_overlay:
        target = Path(args.write_overlay).resolve()
        if target.name == ".env":
            raise SystemExit("Safety block: refusing to overwrite .env directly.")
        bundle = generate_rotated_bundle()
        lines = [
            "# Generated TalentTrace rotated secrets overlay — store in your secret manager, never commit.",
            *[f"{k}={v}" for k, v in bundle.items()],
        ]
        target.write_text("\n".join(lines) + "\n", encoding="utf-8")
        fingerprints = {k: hashlib.sha256(v.encode("utf-8")).hexdigest()[:12] for k, v in bundle.items()}
        print(json.dumps({"written_overlay": str(target), "fingerprints": fingerprints}, indent=2))
        return 0

    env_map = dict(os.environ)
    core_env = Path(__file__).resolve().parents[1] / "services" / "core-api" / ".env"
    if core_env.exists():
        for raw in core_env.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env_map.setdefault(k.strip(), v.strip().strip('"').strip("'"))

    print(json.dumps(audit_environment(env_map), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
