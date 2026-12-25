"""Milestone 14.5.3: unified API error contracts (no LLM calls)."""
from fastapi.testclient import TestClient
import pytest

from backend.app.main import app
from backend.app.api import unified_analysis as endpoint
from backend.app.services.ingestion import DatasetError, MAX_BYTES
from backend.app.services.analytics import AnalyticsError

URL = "/api/v1/agent-analysis/unified"
client = TestClient(app)


def request(content=b"revenue\n10\n", question="Calculate total revenue", filename="sales.csv"):
    return client.post(URL, files={"file": (filename, content, "text/csv")}, data={"question": question})


def test_missing_question_rejected():
    response = client.post(URL, files={"file": ("sales.csv", b"revenue\n10\n", "text/csv")})
    assert response.status_code == 422


def test_short_question_rejected():
    assert request(question="Hi").status_code == 422


def test_oversize_upload_rejected_without_planning(monkeypatch):
    def should_not_run(*args, **kwargs):
        pytest.fail("Workflow must not execute for oversized upload")
    monkeypatch.setattr(endpoint, "run_unified", should_not_run)
    response = request(content=b"x" * (MAX_BYTES + 1))
    assert response.status_code == 413
    assert "10 MiB" in response.json()["detail"]


def test_dataset_error_mapped_to_422(monkeypatch):
    def fake_run(*args, **kwargs):
        raise DatasetError("Invalid dataset")
    monkeypatch.setattr(endpoint, "run_unified", fake_run)
    response = request()
    assert response.status_code == 422
    assert response.json()["detail"] == "Invalid dataset"


def test_analytics_error_mapped_to_422(monkeypatch):
    def fake_run(*args, **kwargs):
        raise AnalyticsError("Invalid analysis")
    monkeypatch.setattr(endpoint, "run_unified", fake_run)
    response = request()
    assert response.status_code == 422
    assert response.json()["detail"] == "Invalid analysis"


def test_unexpected_failure_is_sanitized_503(monkeypatch):
    def fake_run(*args, **kwargs):
        raise RuntimeError("SECRET_INTERNAL_FAILURE_MARKER")
    monkeypatch.setattr(endpoint, "run_unified", fake_run)
    response = request()
    assert response.status_code == 503
    assert response.json()["detail"] == "Agent workflow unavailable"
    assert "SECRET_INTERNAL_FAILURE_MARKER" not in response.text


def test_success_passes_through_workflow_result(monkeypatch):
    expected = {"question": "Calculate total revenue", "plan": {"tasks": ["sql_analyst"]}, "sql": {"rows": [{"result": 10}]}, "status": "completed"}
    def fake_run(question, filename, data):
        assert question == "Calculate total revenue"
        assert filename == "sales.csv"
        assert data == b"revenue\n10\n"
        return expected
    monkeypatch.setattr(endpoint, "run_unified", fake_run)
    response = request()
    assert response.status_code == 200
    assert response.json() == expected
