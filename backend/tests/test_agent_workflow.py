"""Offline multi-agent tests; no Groq quota is consumed."""
import pytest
from backend.app.agents.workflow import analyze

PROFILE = {"rows": 3, "columns": [
    {"name": "sales", "dtype": "float64", "missing": 1},
    {"name": "region", "dtype": "object", "missing": 0},
]}

def test_supervisor_delegates_both_agents():
    result = analyze("Inspect data", PROFILE, planner=lambda q, p: ["discovery", "quality"])
    assert result["trace"] == ["supervisor", "discovery", "quality"]
    assert result["discovery"]["rows"] == 3
    assert result["quality"]["total_missing"] == 1

def test_supervisor_can_route_only_quality():
    result = analyze("Check missing data", PROFILE, planner=lambda q, p: ["quality"])
    assert result["trace"] == ["supervisor", "quality"]
    assert "discovery" not in result

def test_invalid_plan_rejected():
    with pytest.raises(ValueError):
        analyze("Do something", PROFILE, planner=lambda q, p: ["unknown"])

def test_duplicate_tasks_not_repeated():
    result = analyze("Check data", PROFILE, planner=lambda q, p: ["quality", "quality"])
    assert result["trace"] == ["supervisor", "quality"]
