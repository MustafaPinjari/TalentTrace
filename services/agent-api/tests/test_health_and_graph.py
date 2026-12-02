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
