"""Offline API contract tests; mock the live Groq workflow."""
from fastapi.testclient import TestClient
from backend.app.main import create_app
import backend.app.api.agent_analysis as agent_api


def test_upload_runs_agents(monkeypatch):
    def fake_analyze(question, profile):
        assert profile["rows"] == 2
        return {"tasks": ["discovery", "quality"],
                "discovery": {"rows": 2},
                "quality": {"total_missing": 1},
                "trace": ["supervisor", "discovery", "quality"],
                "next_task": "done"}
    monkeypatch.setattr(agent_api, "analyze", fake_analyze)
    client = TestClient(create_app())
    response = client.post("/api/v1/agent-analysis/run",
                           data={"question": "Inspect missing values"},
                           files={"file": ("sales.csv", b"sales,region\n1,North\n,South\n", "text/csv")})
    assert response.status_code == 200
    assert response.json()["status"] == "completed"
    assert response.json()["trace"] == ["supervisor", "discovery", "quality"]


def test_invalid_upload_returns_422():
    client = TestClient(create_app())
    response = client.post("/api/v1/agent-analysis/run",
                           data={"question": "Inspect missing values"},
                           files={"file": ("bad.exe", b"abc")})
    assert response.status_code == 422


def test_question_is_required():
    client = TestClient(create_app())
    response = client.post("/api/v1/agent-analysis/run",
                           files={"file": ("sales.csv", b"x\n1\n")})
    assert response.status_code == 422


def test_workflow_failure_is_not_leaked(monkeypatch):
    def fail(question, profile):
        raise RuntimeError("private upstream detail")
    monkeypatch.setattr(agent_api, "analyze", fail)
    client = TestClient(create_app())
    response = client.post("/api/v1/agent-analysis/run",
                           data={"question": "Inspect missing values"},
                           files={"file": ("sales.csv", b"x\n1\n")})
    assert response.status_code == 503
    assert "private upstream detail" not in response.text
