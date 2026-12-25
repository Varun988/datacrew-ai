"""Unified graph tests with injected plans, no paid or free model calls."""
import pytest
from backend.app.agents.unified_workflow import run_unified

DATA = b"region,revenue\nNorth,10\nSouth,20\nNorth,30\n"

def test_all_workers_and_validation():
    plan = {"tasks": ["discovery", "quality", "sql_analyst"],
            "sql": {"operation": "sum", "column": "revenue", "group_by": None}}
    result = run_unified("Inspect and total revenue", "sales.csv", DATA,
                         planner=lambda q, f: plan)
    assert result["trace"] == ["supervisor", "discovery", "quality", "sql_analyst", "validator"]
    assert result["sql"]["rows"][0]["result"] == 60
    assert result["validation"]["status"] == "verified"
    assert result["discovery"]["rows"] == 3

def test_quality_only():
    result = run_unified("Check missing data", "sales.csv", DATA,
                         planner=lambda q, f: {"tasks": ["quality"], "sql": None})
    assert result["trace"] == ["supervisor", "quality"]
    assert result["sql"] is None

def test_invalid_sql_plan_rejected():
    with pytest.raises(ValueError):
        run_unified("Total revenue", "sales.csv", DATA,
                    planner=lambda q, f: {"tasks": ["sql_analyst"], "sql": None})
