"""API smoke test with stubbed model planner."""
from fastapi.testclient import TestClient
from backend.app.main import create_app
import backend.app.api.unified_analysis as api
from backend.app.agents.unified_workflow import run_unified

def test_unified_endpoint(monkeypatch):
    plan = {"tasks": ["quality", "sql_analyst"],
            "sql": {"operation": "sum", "column": "revenue", "group_by": None}}
    monkeypatch.setattr(api, "run_unified", lambda q, f, d: run_unified(q, f, d,
                                                            planner=lambda question, frame: plan))
    response = TestClient(create_app()).post("/api/v1/agent-analysis/unified",
        data={"question": "Check data and total revenue"},
        files={"file": ("sales.csv", b"revenue\n10\n20\n", "text/csv")})
    assert response.status_code == 200
    assert response.json()["validation"]["status"] == "verified"
    assert response.json()["trace"] == ["supervisor", "quality", "sql_analyst", "validator"]
