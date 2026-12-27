"""Runtime configuration for TalentTrace Assessment Runner."""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from pathlib import Path

from app.adapters import RUNTIME_ADAPTERS


@dataclass(frozen=True)
class RunnerSettings:
    host: str
    port: int
    signing_key: str
    runtime_images: dict[str, str]
    seccomp_profile_path: Path | None
    apparmor_profile: str
    callback_timeout_seconds: float
    max_output_bytes: int
    allowed_clock_skew_seconds: int


def get_runner_settings() -> RunnerSettings:
    explicit_key = os.environ.get("ASSESSMENT_RUNNER_SIGNING_KEY", "").strip()
    if not explicit_key:
        django_secret = os.environ.get(
            "DJANGO_SECRET_KEY", "django-insecure-replace-in-local-env"
        )
        explicit_key = hashlib.sha256(
            f"{django_secret}:talenttrace-runner-v1".encode("utf-8")
        ).hexdigest()

    runtime_images = {
        rid: os.environ.get(adapter.env_image_var, adapter.default_image)
        for rid, adapter in RUNTIME_ADAPTERS.items()
    }
    default_seccomp = Path(__file__).resolve().parent.parent / "docker" / "seccomp-profile.json"
    seccomp_env = os.environ.get("ASSESSMENT_RUNNER_SECCOMP_PROFILE", "").strip()
    seccomp_path = Path(seccomp_env) if seccomp_env else (default_seccomp if default_seccomp.exists() else None)

    return RunnerSettings(
        host=os.environ.get("ASSESSMENT_RUNNER_HOST", "127.0.0.1"),
        port=int(os.environ.get("ASSESSMENT_RUNNER_PORT", "8002")),
        signing_key=explicit_key,
        runtime_images=runtime_images,
        seccomp_profile_path=seccomp_path,
        apparmor_profile=os.environ.get("ASSESSMENT_RUNNER_APPARMOR_PROFILE", "").strip(),
        callback_timeout_seconds=float(
            os.environ.get("ASSESSMENT_RUNNER_CALLBACK_TIMEOUT", "5.0")
        ),
        max_output_bytes=int(os.environ.get("ASSESSMENT_RUNNER_MAX_OUTPUT", "8192")),
        allowed_clock_skew_seconds=300,
    )
