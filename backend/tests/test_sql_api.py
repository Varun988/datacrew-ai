"""Offline SQL API test with a stubbed planner."""
from fastapi.testclient import TestClient
from backend.app.main import create_app
import backend.app.agents.sql_workflow as workflow

def test_sql_api(monkeypatch):
    monkeypatch.setattr(workflow, "groq_sql_planner", lambda q, f: {"operation": "sum", "column": "revenue", "group_by": None})
    # The default argument in analyze_sql is bound at definition time; stub the API entrypoint instead.
    import backend.app.api.sql_analysis as api
    original = workflow.analyze_sql
    monkeypatch.setattr(api, "analyze_sql", lambda q, name, data: original(q, name, data,
        planner=lambda question, frame: {"operation": "sum", "column": "revenue", "group_by": None}))
    response = TestClient(create_app()).post("/api/v1/agent-analysis/query",
        data={"question": "Total revenue"},
        files={"file": ("sales.csv", b"revenue\n10\n20\n", "text/csv")})
    assert response.status_code == 200
    assert response.json()["result"]["rows"][0]["result"] == 30
