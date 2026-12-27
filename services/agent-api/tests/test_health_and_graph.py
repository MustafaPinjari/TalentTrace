import unittest

from fastapi.testclient import TestClient

from app.graphs.orchestrator import (
    AGENT_NODE_NAMES,
    checkpointed_orchestrator_graph,
    orchestrator_graph,
)
from app.main import app


class AgentApiOrchestrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)

    def test_health_and_graph_metadata(self) -> None:
        health = self.client.get("/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json()["status"], "ok")
        self.assertTrue(health.json()["orchestrator_ready"])

        graph_res = self.client.get("/api/v1/orchestration/graph")
        self.assertEqual(graph_res.status_code, 200)
        data = graph_res.json()
        self.assertEqual(len(data["nodes"]), 7)
        self.assertEqual(data["nodes"], AGENT_NODE_NAMES)
        self.assertTrue(data["conditional_routing"])
        self.assertFalse(data["autonomous_eligibility_allowed"])
        self.assertEqual(data["final_decision_authority"], "human_placement_officer")

    def test_docs_endpoint_available(self) -> None:
        response = self.client.get("/docs")
        self.assertEqual(response.status_code, 200)

    def test_conditional_routing_and_evidence_intelligence(self) -> None:
        ev_res = self.client.post(
            "/api/v1/orchestration/analyze-evidence",
            json={
                "tenant_id": "demo-tenant",
                "student_id": "demo-student",
                "title": "Django PostgreSQL Audit API",
                "kind": "repository",
                "source_url": "https://github.com/example/repo",
                "summary": "Built tenant-isolated endpoints with PostgreSQL and Python testing.",
                "claimed_skills": ["Django"],
            },
        )
        self.assertEqual(ev_res.status_code, 200)
        ev_data = ev_res.json()
        self.assertTrue(ev_data["requires_human_approval"])
        self.assertIn("PostgreSQL", ev_data["detected_signals"])
        self.assertEqual(
            ev_data["execution_trace"],
            ["evidence_intelligence", "competency_verification", "governance"],
        )

    def test_industry_intelligence_job_analysis_route(self) -> None:
        job_res = self.client.post(
            "/api/v1/orchestration/analyze-job",
            json={
                "tenant_id": "demo-tenant",
                "role_title": "Platform Backend Engineer",
                "description": "Requires strong Python, Django, PostgreSQL, RBAC, and Testing experience.",
            },
        )
        self.assertEqual(job_res.status_code, 200)
        data = job_res.json()
        self.assertIn("PostgreSQL", data["extracted_skills"])
        self.assertIn("RBAC", data["extracted_skills"])
        self.assertEqual(data["execution_trace"], ["industry_intelligence", "governance"])

    def test_skill_gap_and_advisory_shortlist_explainability(self) -> None:
        gap_res = self.client.post(
            "/api/v1/orchestration/skill-gap",
            json={
                "tenant_id": "demo-tenant",
                "student_id": "demo-student",
                "target_role": "Backend Engineer",
                "required_skills": ["Python", "Django", "System Design"],
                "student_skills": [
                    {"skill_name": "Python", "verification_state": "verified", "confidence_score": 90},
                    {"skill_name": "Django", "verification_state": "claimed", "confidence_score": 30},
                ],
            },
        )
        self.assertEqual(gap_res.status_code, 200)
        gap_data = gap_res.json()
        self.assertEqual(gap_data["matched_skills"], ["Python"])
        self.assertEqual(gap_data["missing_skills"], ["Django", "System Design"])
        self.assertEqual(gap_data["unverified_claimed_skills"], ["Django"])
        self.assertTrue(len(gap_data["gap_details"]) == 2)
        self.assertIn("what_is_missing", gap_data["gap_details"][0])
        self.assertIn("why_it_matters", gap_data["gap_details"][0])
        self.assertIn("what_to_do", gap_data["gap_details"][0])
        self.assertIn("demonstrating_evidence", gap_data["gap_details"][0])
        self.assertTrue(gap_data["requires_human_approval"])

        short_res = self.client.post(
            "/api/v1/orchestration/advisory-shortlist",
            json={
                "tenant_id": "demo-tenant",
                "student_id": "demo-student",
                "drive_role": "Backend Engineer",
                "required_skills": ["Python", "Django"],
                "min_cgpa": 7.5,
                "student_cgpa": 8.6,
                "student_skills": [
                    {"skill_name": "Python", "verification_state": "verified", "confidence_score": 90}
                ],
            },
        )
        self.assertEqual(short_res.status_code, 200)
        short_data = short_res.json()
        self.assertEqual(short_data["matched_verified_skills"], ["Python"])
        self.assertTrue(short_data["cgpa_meets_threshold"])
        self.assertTrue(short_data["requires_human_approval"])
        self.assertTrue(len(short_data["missing_evidence"]) == 1)

    def test_full_pipeline_and_checkpointed_invocation(self) -> None:
        result = orchestrator_graph.invoke(
            {
                "tenant_id": "demo-tenant",
                "student_id": "demo-student",
                "workflow_goal": "full_pipeline",
                "evidence_title": "System Project",
                "evidence_summary": "Built FastAPI service using Python and PostgreSQL.",
            }
        )
        self.assertEqual(result["execution_trace"], AGENT_NODE_NAMES)
        self.assertTrue(result["requires_human_approval"])

        ckpt_res = checkpointed_orchestrator_graph.invoke(
            {
                "tenant_id": "demo-tenant",
                "student_id": "demo-student",
                "workflow_goal": "analyze_job",
                "target_role": "Data Engineer",
                "job_description": "SQL and Python data pipelines.",
            },
            config={"configurable": {"thread_id": "thread-test-1"}},
        )
        self.assertEqual(
            ckpt_res["execution_trace"], ["industry_intelligence", "governance"]
        )

    def test_question_generation_and_code_defense_endpoints(self) -> None:
        q_res = self.client.post(
            "/api/v1/orchestration/generate-questions",
            json={
                "tenant_id": "demo-tenant",
                "skill_name": "Django",
                "difficulty": "intermediate",
                "count": 3,
            },
        )
        self.assertEqual(q_res.status_code, 200)
        q_data = q_res.json()
        self.assertEqual(len(q_data["questions"]), 3)
        self.assertTrue(all(q["safety_checked"] for q in q_data["questions"]))
        self.assertIn("parameter_pool", q_data["questions"][0])

        code = """
from django.db import transaction

def approve_order(institution_id, order_id):
    with transaction.atomic():
        qs = Order.objects.select_for_update().filter(institution_id=institution_id, id=order_id)
        item = qs.select_related("student").first()
        return item
"""
        cd_res = self.client.post(
            "/api/v1/orchestration/code-defense/generate",
            json={
                "tenant_id": "demo-tenant",
                "target_skill": "Django",
                "submitted_code": code,
                "count": 3,
            },
        )
        self.assertEqual(cd_res.status_code, 200)
        questions = cd_res.json()["questions"]
        self.assertGreaterEqual(len(questions), 2)
        self.assertTrue(any("atomic" in q["question"] or "select_related" in q["question"] for q in questions))

        eval_res = self.client.post(
            "/api/v1/orchestration/code-defense/evaluate",
            json={
                "tenant_id": "demo-tenant",
                "target_skill": "Django",
                "submitted_code": code,
                "questions": questions,
                "answers": [
                    {
                        "question_id": q["id"],
                        "answer": "Used transaction.atomic with select_for_update to avoid concurrent race conditions and select_related to join student in one SQL query with institution_id filter.",
                    }
                    for q in questions
                ],
            },
        )
        self.assertEqual(eval_res.status_code, 200)
        eval_data = eval_res.json()
        self.assertGreaterEqual(eval_data["overall_score"], 60)
        self.assertIn(eval_data["recommendation"], ("clear", "human_review"))

    def test_mocked_live_llm_retry_schema_tokens_cost_and_correlation_id(self) -> None:
        import json as _json
        import httpx as _httpx
        from unittest.mock import patch
        from app.services.llm_provider import LLMProviderClient

        calls = {"n": 0}

        def _handler(request: _httpx.Request) -> _httpx.Response:
            calls["n"] += 1
            if calls["n"] == 1:
                return _httpx.Response(429, headers={"Retry-After": "0.01"}, json={"error": "rate"})
            return _httpx.Response(
                200,
                json={
                    "model": "gpt-4o-mini",
                    "usage": {"prompt_tokens": 1000, "completion_tokens": 500, "total_tokens": 1500},
                    "choices": [
                        {
                            "message": {
                                "content": _json.dumps(
                                    {
                                        "title": "Tenant Safe Index Variant",
                                        "prompt_template": "Design composite index on {{tbl}}",
                                        "parameter_pool": {"tbl": ["badges_award"]},
                                        "evaluation_rubric": ["institution_id leading column"],
                                    }
                                )
                            }
                        }
                    ],
                },
            )

        mock_client = _httpx.Client(transport=_httpx.MockTransport(_handler))
        client_inst = LLMProviderClient(timeout_seconds=2.0, max_retries=2)
        with patch.object(client_inst.settings, "llm_api_key", "sk-mock-test"):
            data, mode = client_inst.complete_json(
                system_prompt="s",
                user_prompt="u",
                required_keys=["title", "prompt_template"],
                correlation_id="corr-phase4-test",
                http_client=mock_client,
            )
        self.assertEqual(calls["n"], 2)
        self.assertEqual(mode, "live_llm")
        self.assertEqual(data["title"], "Tenant Safe Index Variant")
        self.assertEqual(client_inst.last_usage["total_tokens"], 1500)
        self.assertGreater(client_inst.last_usage["cost_usd"], 0.0)
        self.assertEqual(client_inst.last_usage["correlation_id"], "corr-phase4-test")

        # Correlation header propagation & new Phase 4A variation/feedback endpoints
        v_res = self.client.post(
            "/api/v1/orchestration/question-variation",
            headers={"X-Correlation-ID": "trace-4a-var"},
            json={
                "tenant_id": "demo",
                "skill_name": "PostgreSQL",
                "base_title": "RLS Check",
                "base_prompt": "Enforce WITH CHECK",
            },
        )
        self.assertEqual(v_res.status_code, 200)
        self.assertEqual(v_res.headers.get("X-Correlation-ID"), "trace-4a-var")

        fb_res = self.client.post(
            "/api/v1/orchestration/assessment-feedback",
            json={
                "tenant_id": "demo",
                "target_skill": "PostgreSQL",
                "deterministic_score": 88,
                "submitted_notes": "Used composite FK",
            },
        )
        self.assertEqual(fb_res.status_code, 200)
        self.assertTrue(fb_res.json()["advisory_only"])

    def test_malformed_llm_json_falls_back_cleanly_and_tracks_prompt_version(self) -> None:
        import httpx as _httpx
        from unittest.mock import patch
        from app.services.llm_provider import LLMProviderClient

        def _bad_json_handler(request: _httpx.Request) -> _httpx.Response:
            return _httpx.Response(
                200,
                json={
                    "model": "gpt-4o-mini",
                    "choices": [{"message": {"content": "{malformed json response"}}],
                },
            )

        mock_client = _httpx.Client(transport=_httpx.MockTransport(_bad_json_handler))
        client_inst = LLMProviderClient(timeout_seconds=1.0, max_retries=0)
        self.assertEqual(client_inst.provider_metadata["prompt_version"], client_inst.settings.prompt_version)
        self.assertTrue(bool(client_inst.provider_metadata["prompt_version"]))
        with patch.object(client_inst.settings, "llm_api_key", "sk-mock-test"):
            data, mode = client_inst.complete_json(
                system_prompt="s",
                user_prompt="u",
                required_keys=["title"],
                correlation_id="corr-bad-json",
                http_client=mock_client,
            )
        self.assertIsNone(data)
        self.assertEqual(mode, "deterministic_dev_adapter")

    def test_placeholder_key_rejected_and_http_403_diagnosed_without_leaking_secrets(self) -> None:
        import httpx as _httpx
        from unittest.mock import patch
        from app.services.llm_provider import LLMProviderClient, assess_api_key_hygiene

        ok_ph, reason_ph = assess_api_key_hygiene("replace-with-real-api-key")
        self.assertFalse(ok_ph)
        self.assertIn("placeholder_key_rejected", reason_ph)

        diag_res = self.client.get("/api/v1/orchestration/provider-health")
        self.assertEqual(diag_res.status_code, 200)
        self.assertEqual(diag_res.json()["inference_mode"], "deterministic_dev_adapter")
        self.assertFalse(diag_res.json()["key_valid_format"])

        def _forbidden_handler(request: _httpx.Request) -> _httpx.Response:
            return _httpx.Response(403, json={"error": {"message": "Invalid API key"}})

        mock_client = _httpx.Client(transport=_httpx.MockTransport(_forbidden_handler))
        client_inst = LLMProviderClient(timeout_seconds=1.0, max_retries=0)
        secret_sample = "sk-live-secret-999999999999"
        with patch.object(client_inst.settings, "llm_api_key", secret_sample):
            data, mode = client_inst.complete_json(
                system_prompt="s",
                user_prompt="u",
                required_keys=["title"],
                correlation_id="corr-403",
                http_client=mock_client,
            )
        self.assertIsNone(data)
        self.assertEqual(mode, "deterministic_dev_adapter")
        diag = client_inst.provider_diagnostics()
        self.assertEqual(diag["last_error_code"], "http_403")
        self.assertNotIn(secret_sample, str(diag))

    def test_live_provider_timeout_falls_back_cleanly_and_exposes_config(self) -> None:
        import httpx as _httpx
        from unittest.mock import patch
        from app.services.llm_provider import LLMProviderClient

        diag_res = self.client.get("/api/v1/orchestration/provider-health")
        self.assertEqual(diag_res.status_code, 200)
        body = diag_res.json()
        for key in ("provider", "model", "base_url", "prompt_version", "inference_mode", "key_valid_format"):
            self.assertIn(key, body)

        def _timeout_handler(request: _httpx.Request) -> _httpx.Response:
            raise _httpx.ReadTimeout("Simulated upstream LLM timeout")

        mock_client = _httpx.Client(transport=_httpx.MockTransport(_timeout_handler))
        client_inst = LLMProviderClient(timeout_seconds=0.5, max_retries=0)
        with patch.object(client_inst.settings, "llm_api_key", "sk-live-timeout-sample-123456"):
            data, mode = client_inst.complete_json(
                system_prompt="s",
                user_prompt="u",
                required_keys=["title"],
                correlation_id="corr-timeout",
                http_client=mock_client,
            )
        self.assertIsNone(data)
        self.assertEqual(mode, "deterministic_dev_adapter")
        self.assertTrue(bool(client_inst.provider_diagnostics()["last_error_code"]))


if __name__ == "__main__":
    unittest.main()
