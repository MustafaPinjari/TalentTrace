"""Isolated multi-runtime container execution engine and signed callback dispatcher."""

from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import httpx

from app.adapters import get_runtime_adapter
from app.config import RunnerSettings, get_runner_settings
from app.security import sanitize_output, sign_envelope, validate_job_envelope


def is_docker_available() -> bool:
    docker_bin = shutil.which("docker")
    if not docker_bin:
        return False
    try:
        proc = subprocess.run(
            [docker_bin, "info", "--format", "{{.ServerVersion}}"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        return proc.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def _safe_entrypoint(raw: str) -> str:
    cleaned = raw.strip()
    if any(ch in cleaned for ch in (";", "&", "|", "$", "`", "<", ">", "(", ")", "\n", "\r")):
        raise ValueError("Unsafe shell metacharacters rejected in entrypoint.")
    if not cleaned or not re.fullmatch(r"[A-Za-z0-9_.\- /+=]+", cleaned):
        raise ValueError("Unsafe entrypoint characters rejected.")
    return cleaned


def build_docker_sandbox_command(
    *,
    job: dict[str, Any],
    workspace_dir: Path,
    settings: RunnerSettings,
) -> list[str]:
    """Builds hardened read-only container invocation with zero network, seccomp, and dropped caps."""
    limits = job["limits"]
    runtime_id = job["runtime"]
    adapter = get_runtime_adapter(runtime_id)
    image = settings.runtime_images.get(runtime_id, adapter.default_image)
    entrypoint = _safe_entrypoint(job.get("entrypoint") or adapter.default_entrypoint)
    shell_cmd = f"{adapter.compile_step} && {entrypoint}" if adapter.compile_step else entrypoint

    sec_opts = ["--cap-drop=ALL", "--security-opt=no-new-privileges:true"]
    if settings.seccomp_profile_path and settings.seccomp_profile_path.exists():
        sec_opts.extend(["--security-opt", f"seccomp={settings.seccomp_profile_path}"])
    if settings.apparmor_profile:
        sec_opts.extend(["--security-opt", f"apparmor={settings.apparmor_profile}"])

    return [
        "docker",
        "run",
        "--rm",
        "-i",
        "--network=none",
        "--read-only",
        "--tmpfs",
        f"/tmp:rw,noexec,nosuid,nodev,size={adapter.tmpfs_size}" if not adapter.supports_compiled_binary else f"/tmp:rw,nosuid,nodev,size={adapter.tmpfs_size}",
        f"--cpus={limits['cpu_cores']}",
        f"--memory={limits['memory_mb']}m",
        f"--memory-swap={limits['memory_mb']}m",
        f"--pids-limit={limits['max_pids']}",
        *sec_opts,
        "--user=65534:65534",
        "-e",
        "HOME=/tmp",
        "-e",
        "PYTHONDONTWRITEBYTECODE=1",
        "-v",
        f"{str(workspace_dir)}:/workspace:ro",
        "-w",
        "/workspace",
        image,
        "sh",
        "-c",
        shell_cmd,
    ]


def parse_test_counts(output: str, returncode: int) -> tuple[int, int, int]:
    """Extracts deterministic test counts across Python, Node, Go, Rust, SQL, and compiled runners."""
    # Python unittest
    m_unit = re.search(r"Ran\s+(\d+)\s+test", output)
    if m_unit:
        total = int(m_unit.group(1))
        m_fail = re.search(r"FAILED\s*\(([^)]+)\)", output)
        if returncode == 0 and not m_fail:
            return total, total, 0
        failed = 0
        if m_fail:
            for num in re.findall(r"(?:failures|errors)=(\d+)", m_fail.group(1)):
                failed += int(num)
        failed = min(total, max(failed, 1 if returncode != 0 else 0))
        return total, max(0, total - failed), failed

    # Rust cargo/rustc --test: "test result: ok. X passed; Y failed;"
    m_rust = re.search(r"test result:.*?(\d+)\s+passed;\s+(\d+)\s+failed", output)
    if m_rust:
        p, f = int(m_rust.group(1)), int(m_rust.group(2))
        return p + f, p, f

    # Node --test: "# pass X" / "# fail Y"
    m_node_p = re.search(r"#\s*pass\s+(\d+)", output)
    m_node_f = re.search(r"#\s*fail\s+(\d+)", output)
    if m_node_p or m_node_f:
        p = int(m_node_p.group(1)) if m_node_p else 0
        f = int(m_node_f.group(1)) if m_node_f else 0
        return p + f, p, f

    # Go test: count "--- PASS:" and "--- FAIL:"
    go_passes = len(re.findall(r"^--- PASS:", output, re.MULTILINE))
    go_fails = len(re.findall(r"^--- FAIL:", output, re.MULTILINE))
    if go_passes or go_fails:
        return go_passes + go_fails, go_passes, go_fails

    passed_m = re.search(r"(\d+)\s+passed", output)
    failed_m = re.search(r"(\d+)\s+failed", output)
    if passed_m or failed_m:
        p = int(passed_m.group(1)) if passed_m else 0
        f = int(failed_m.group(1)) if failed_m else (0 if returncode == 0 else 1)
        return p + f, p, f

    return (1, 1, 0) if returncode == 0 else (1, 0, 1)


def post_signed_callback(
    *,
    callback_url: str,
    result_envelope: dict[str, Any],
    signing_key: str,
    timeout_seconds: float = 5.0,
    max_retries: int = 2,
) -> bool:
    """Delivers HMAC-signed AssessmentResultEnvelope callback with bounded exponential backoff."""
    signature = sign_envelope(result_envelope, signing_key)
    headers = {
        "Content-Type": "application/json",
        "X-Runner-Signature": signature,
    }
    for attempt in range(max_retries + 1):
        try:
            with httpx.Client(timeout=timeout_seconds) as client:
                resp = client.post(callback_url, headers=headers, json=result_envelope)
                if 200 <= resp.status_code < 300:
                    return True
        except httpx.HTTPError:
            pass
        if attempt < max_retries:
            time.sleep(0.25 * (2**attempt))
    return False


def execute_assessment_job(
    *,
    envelope: dict[str, Any],
    signature: str,
    files: dict[str, str],
    callback_url: str = "",
    settings: RunnerSettings | None = None,
    docker_available_fn: Callable[[], bool] = is_docker_available,
    run_command_fn: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
) -> tuple[dict[str, Any], str]:
    """Validates job signature & contract, runs in isolated container (or refuses safely)."""
    cfg = settings or get_runner_settings()
    ok, reason = validate_job_envelope(
        envelope,
        signature=signature,
        signing_key=cfg.signing_key,
        clock_skew_seconds=cfg.allowed_clock_skew_seconds,
    )
    if not ok:
        raise PermissionError(reason)

    get_runtime_adapter(envelope["runtime"])
    job_id = envelope["job_id"]
    submission_id = envelope["submission_id"]
    timeout_seconds = int(envelope["limits"]["timeout_seconds"])
    stdin_data = envelope.get("stdin") or ""
    t0 = time.monotonic()

    if not docker_available_fn():
        result = {
            "job_id": job_id,
            "submission_id": submission_id,
            "status": "runner_error",
            "duration_ms": int((time.monotonic() - t0) * 1000),
            "tests_total": 0,
            "tests_passed": 0,
            "tests_failed": 0,
            "sanitized_summary": (
                "Isolated container runtime (Docker/OCI) is not available on this host; "
                "host subprocess execution refused to preserve sandbox security boundary."
            ),
            "completed_at": datetime.now(timezone.utc).isoformat(),
        }
        res_sig = sign_envelope(result, cfg.signing_key)
        if callback_url:
            post_signed_callback(
                callback_url=callback_url,
                result_envelope=result,
                signing_key=cfg.signing_key,
                timeout_seconds=cfg.callback_timeout_seconds,
            )
        return result, res_sig

    with tempfile.TemporaryDirectory(prefix="tt_sandbox_") as tmp:
        workspace = Path(tmp).resolve()
        for rel_path, content in files.items():
            clean_rel = Path(rel_path)
            if clean_rel.is_absolute() or ".." in clean_rel.parts:
                raise ValueError(f"Unsafe submission file path rejected: {rel_path}")
            target = (workspace / clean_rel).resolve()
            if not str(target).startswith(str(workspace)):
                raise ValueError("Path traversal outside workspace rejected.")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")

        cmd = build_docker_sandbox_command(
            job=envelope, workspace_dir=workspace, settings=cfg
        )
        try:
            proc = run_command_fn(
                cmd,
                input=stdin_data,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                check=False,
            )
            duration_ms = int((time.monotonic() - t0) * 1000)
            combined = f"{proc.stdout}\n{proc.stderr}".strip()
            total, passed, failed = parse_test_counts(combined, proc.returncode)
            if proc.returncode == 137:
                status = "memory_exceeded"
            elif proc.returncode == 0 and failed == 0:
                status = "passed"
            else:
                status = "failed"
            summary = sanitize_output(combined, max_bytes=cfg.max_output_bytes)
        except subprocess.TimeoutExpired as exc:
            duration_ms = int((time.monotonic() - t0) * 1000)
            raw_out = f"{exc.stdout or ''}\n{exc.stderr or ''}".strip()
            total, passed, failed = 1, 0, 1
            status = "timed_out"
            summary = sanitize_output(
                f"Execution timed out after {timeout_seconds}s.\n{raw_out}",
                max_bytes=cfg.max_output_bytes,
            )

    result = {
        "job_id": job_id,
        "submission_id": submission_id,
        "status": status,
        "duration_ms": duration_ms,
        "tests_total": total,
        "tests_passed": passed,
        "tests_failed": failed,
        "sanitized_summary": summary,
        "completed_at": datetime.now(timezone.utc).isoformat(),
    }
    res_sig = sign_envelope(result, cfg.signing_key)
    if callback_url:
        post_signed_callback(
            callback_url=callback_url,
            result_envelope=result,
            signing_key=cfg.signing_key,
            timeout_seconds=cfg.callback_timeout_seconds,
        )
    return result, res_sig
