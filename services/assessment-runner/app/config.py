"""Runtime configuration for TalentTrace Assessment Runner."""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class RunnerSettings:
    host: str
    port: int
    signing_key: str
    docker_python_image: str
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

    return RunnerSettings(
        host=os.environ.get("ASSESSMENT_RUNNER_HOST", "127.0.0.1"),
        port=int(os.environ.get("ASSESSMENT_RUNNER_PORT", "8002")),
        signing_key=explicit_key,
        docker_python_image=os.environ.get(
            "ASSESSMENT_RUNNER_PYTHON_IMAGE", "python:3.12-slim"
        ),
        callback_timeout_seconds=float(
            os.environ.get("ASSESSMENT_RUNNER_CALLBACK_TIMEOUT", "5.0")
        ),
        max_output_bytes=int(os.environ.get("ASSESSMENT_RUNNER_MAX_OUTPUT", "8192")),
        allowed_clock_skew_seconds=300,
    )
