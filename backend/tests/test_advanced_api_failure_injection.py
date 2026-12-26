"""Exercise advanced SQL failures through the actual unified HTTP route.

All model calls are mocked. These tests must not consume Groq quota.
"""
from unittest.mock import patch
import pytest
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.services.groq_reliability import AdvancedSQLPlannerError
from backend.app.services.advanced_sql_hardening import AdvancedSQLResultError

ENDPOINT = "/api/v1/agent-analysis/unified"
CSV = b"region,revenue\nNorth,1000\nSouth,2000\n"
QUESTION = "advanced: show total revenue by region"

@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("DATACREW_ENABLE_ADVANCED_SQL", "true")
    with TestClient(app, raise_server_exceptions=False) as instance:
        yield instance

def request(client):
    return client.post(ENDPOINT, data={"question": QUESTION},
                       files={"file": ("sales.csv", CSV, "text/csv")})

@pytest.mark.parametrize("error,status,detail", [
    (AdvancedSQLPlannerError("Advanced SQL planner temporarily unavailable"), 503, "temporarily unavailable"),
    (AdvancedSQLPlannerError("Advanced SQL planner could not produce a valid plan"), 502, "valid query plan"),
    (AdvancedSQLResultError("secret dataset value 123"), 500, "verification failed"),
])
def test_advanced_failure_http_contract(client, error, status, detail):
    # This is the bridge's imported symbol, not the original workflow function.
    with patch("backend.app.agents.advanced_sql_workflow.run_advanced_sql", side_effect=error) as mocked:
        response = request(client)
    assert mocked.called, "Advanced bridge not reached; check route and feature flag"
    assert response.status_code == status, response.text
    payload = response.json()
    assert detail in payload.get("detail", "")
    assert "secret" not in response.text
    assert "Traceback" not in response.text
    if status == 503:
        assert response.headers.get("retry-after") == "2"


def test_advanced_handlers_registered_on_real_app():
    assert AdvancedSQLPlannerError in app.exception_handlers
    assert AdvancedSQLResultError in app.exception_handlers
