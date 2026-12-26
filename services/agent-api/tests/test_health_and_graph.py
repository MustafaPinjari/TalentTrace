import unittest

from fastapi.testclient import TestClient

from app.graphs.orchestrator import AGENT_NODE_NAMES, orchestrator_graph
from app.main import app


class AgentApiSmokeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)

    def test_health_endpoint(self) -> None:
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "status": "ok",
                "service": "agent-api",
                "orchestrator_ready": True,
            },
        )

    def test_docs_endpoint_available(self) -> None:
        response = self.client.get("/docs")
        self.assertEqual(response.status_code, 200)

    def test_graph_metadata_enforces_human_authority(self) -> None:
        response = self.client.get("/api/v1/orchestration/graph")
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["nodes"], AGENT_NODE_NAMES)
        self.assertFalse(payload["autonomous_eligibility_allowed"])
        self.assertEqual(
            payload["final_decision_authority"],
            "human_placement_officer",
        )

    def test_analyze_evidence_and_skill_gap_endpoints(self) -> None:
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

        gap_res = self.client.post(
            "/api/v1/orchestration/skill-gap",
            json={
                "tenant_id": "demo-tenant",
                "student_id": "demo-student",
                "target_role": "Backend Engineer",
                "required_skills": ["Python", "Django", "System Design"],
                "student_skills": [
                    {"skill_name": "Python", "verification_state": "verified", "confidence_score": 90}
                ],
            },
        )
        self.assertEqual(gap_res.status_code, 200)
        gap_data = gap_res.json()
        self.assertEqual(gap_data["matched_skills"], ["Python"])
        self.assertEqual(gap_data["missing_skills"], ["Django", "System Design"])
        self.assertTrue(gap_data["requires_human_approval"])

    def test_compiled_langgraph_invokes_with_human_approval_guard(self) -> None:
        result = orchestrator_graph.invoke(
            {
                "tenant_id": "demo-tenant",
                "student_id": "demo-student",
                "workflow_goal": "verify_scaffold",
            }
        )
        self.assertTrue(result["requires_human_approval"])
        self.assertEqual(
            result["final_decision_authority"],
            "human_placement_officer",
        )


if __name__ == "__main__":
    unittest.main()
