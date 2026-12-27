"""Comprehensive tests for assessment-runner HMAC security, sandbox isolation, and AST plagiarism."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import subprocess
import unittest
import uuid

from fastapi.testclient import TestClient

from app.ast_plagiarism import analyze_code_plagiarism
from app.config import get_runner_settings
from app.main import app
from app.sandbox import build_docker_sandbox_command, execute_assessment_job
from app.security import sanitize_output, sign_envelope


def _sample_job(**overrides) -> dict:
    now = datetime.now(timezone.utc)
    job = {
        "job_id": str(uuid.uuid4()),
        "tenant_id": str(uuid.uuid4()),
        "assessment_id": str(uuid.uuid4()),
        "submission_id": str(uuid.uuid4()),
        "runtime": "python-3.12",
        "limits": {
            "timeout_seconds": 15,
            "memory_mb": 256,
            "cpu_cores": 0.5,
            "max_pids": 32,
            "network_enabled": False,
        },
        "entrypoint": "python -m unittest discover -s tests",
        "issued_at": now.isoformat(),
        "expires_at": (now + timedelta(minutes=5)).isoformat(),
    }
    job.update(overrides)
    return job


class AssessmentRunnerSecurityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.cfg = get_runner_settings()
        self.client = TestClient(app)

    def test_rejects_invalid_or_missing_signature(self) -> None:
        job = _sample_job()
        resp = self.client.post(
            "/api/v1/jobs/execute",
            json={"envelope": job, "files": {"solution.py": "x = 1"}},
            headers={"X-Runner-Signature": "deadbeef"},
        )
        self.assertEqual(resp.status_code, 403)

    def test_rejects_expired_and_network_enabled_jobs(self) -> None:
        past = datetime.now(timezone.utc) - timedelta(minutes=10)
        expired_job = _sample_job(
            issued_at=(past - timedelta(minutes=5)).isoformat(),
            expires_at=past.isoformat(),
        )
        sig = sign_envelope(expired_job, self.cfg.signing_key)
        resp = self.client.post(
            "/api/v1/jobs/execute",
            json={"envelope": expired_job, "files": {}},
            headers={"X-Runner-Signature": sig},
        )
        self.assertEqual(resp.status_code, 403)

        net_job = _sample_job(
            limits={
                "timeout_seconds": 10,
                "memory_mb": 128,
                "cpu_cores": 0.5,
                "max_pids": 16,
                "network_enabled": True,
            }
        )
        sig2 = sign_envelope(net_job, self.cfg.signing_key)
        resp2 = self.client.post(
            "/api/v1/jobs/execute",
            json={"envelope": net_job, "files": {}},
            headers={"X-Runner-Signature": sig2},
        )
        self.assertEqual(resp2.status_code, 403)

    def test_refuses_host_execution_when_docker_unavailable(self) -> None:
        job = _sample_job()
        sig = sign_envelope(job, self.cfg.signing_key)
        result, result_sig = execute_assessment_job(
            envelope=job,
            signature=sig,
            files={"solution.py": "import os; os.system('whoami')"},
            docker_available_fn=lambda: False,
        )
        self.assertEqual(result["status"], "runner_error")
        self.assertIn("refused", result["sanitized_summary"].lower())
        self.assertTrue(len(result_sig) == 64)

    def test_hardened_docker_command_and_path_traversal_block(self) -> None:
        job = _sample_job()
        sig = sign_envelope(job, self.cfg.signing_key)
        with self.assertRaises(ValueError):
            execute_assessment_job(
                envelope=job,
                signature=sig,
                files={"../../etc/passwd": "bad"},
                docker_available_fn=lambda: True,
            )

        from pathlib import Path

        cmd = build_docker_sandbox_command(
            job=job, workspace_dir=Path("/tmp/ws"), settings=self.cfg
        )
        joined = " ".join(cmd)
        self.assertIn("--network=none", joined)
        self.assertIn("--read-only", joined)
        self.assertIn("--cap-drop=ALL", joined)
        self.assertIn("--security-opt=no-new-privileges", joined)
        self.assertIn("--user=65534:65534", joined)

    def test_executes_sandbox_handles_pass_timeout_and_oom(self) -> None:
        job = _sample_job()
        sig = sign_envelope(job, self.cfg.signing_key)

        def fake_pass(cmd, **kwargs):
            return subprocess.CompletedProcess(
                cmd, 0, stdout="Ran 3 tests in 0.02s\nOK", stderr=""
            )

        res_ok, _ = execute_assessment_job(
            envelope=job,
            signature=sig,
            files={"solution.py": "def solve(): return 1"},
            docker_available_fn=lambda: True,
            run_command_fn=fake_pass,
        )
        self.assertEqual(res_ok["status"], "passed")
        self.assertEqual(res_ok["tests_total"], 3)
        self.assertEqual(res_ok["tests_passed"], 3)

        def fake_timeout(cmd, **kwargs):
            raise subprocess.TimeoutExpired(cmd, timeout=15, output="looping...")

        res_to, _ = execute_assessment_job(
            envelope=job,
            signature=sig,
            files={"solution.py": "while True: pass"},
            docker_available_fn=lambda: True,
            run_command_fn=fake_timeout,
        )
        self.assertEqual(res_to["status"], "timed_out")

        def fake_oom(cmd, **kwargs):
            return subprocess.CompletedProcess(cmd, 137, stdout="", stderr="Killed")

        res_oom, _ = execute_assessment_job(
            envelope=job,
            signature=sig,
            files={"solution.py": "x = [0] * 10**9"},
            docker_available_fn=lambda: True,
            run_command_fn=fake_oom,
        )
        self.assertEqual(res_oom["status"], "memory_exceeded")

    def test_output_sanitizer_redacts_secrets_and_caps_bytes(self) -> None:
        noisy = "\x1b[31mFAIL\x1b[0m POSTGRES_PASSWORD=supersecret\n" + ("A" * 10000)
        cleaned = sanitize_output(noisy, max_bytes=512)
        self.assertNotIn("supersecret", cleaned)
        self.assertIn("[REDACTED]", cleaned)
        self.assertLessEqual(len(cleaned.encode("utf-8")), 512)

    def test_ast_plagiarism_catches_renamed_variables_and_preserves_privacy(self) -> None:
        original = """
def get_active_orders(institution_id, user_id):
    '''Fetch tenant scoped orders.'''
    rows = Order.objects.filter(institution_id=institution_id, owner_id=user_id).select_related("student")
    return [row.id for row in rows]
"""
        renamed = """
def fetch_items(tenant_uuid, account_uuid):
    # copied and renamed vars
    records = Order.objects.filter(institution_id=tenant_uuid, owner_id=account_uuid).select_related("student")
    return [rec.id for rec in records]
"""
        distinct = """
def fib(n):
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a
"""
        report_high = analyze_code_plagiarism(
            target_code=renamed,
            prior_submissions=[{"attempt_id": "att-1", "code": original}],
            advisory_threshold=75,
        )
        self.assertGreaterEqual(report_high["max_similarity_percent"], 80)
        self.assertTrue(report_high["advisory_flag"])
        self.assertNotIn("Order.objects", str(report_high))

        report_low = analyze_code_plagiarism(
            target_code=distinct,
            prior_submissions=[{"attempt_id": "att-1", "code": original}],
            advisory_threshold=75,
        )
        self.assertLess(report_low["max_similarity_percent"], 50)
        self.assertFalse(report_low["advisory_flag"])


if __name__ == "__main__":
    unittest.main()
