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


if __name__ == "__main__":
    unittest.main()
