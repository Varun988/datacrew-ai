"""Offline SQL agent tests: no Groq quota consumed."""
import pytest
from backend.app.agents.sql_workflow import analyze_sql
from backend.app.services.analytics import AnalyticsError

DATA = b"region,revenue\nNorth,10\nSouth,20\nNorth,30\n"

def test_sum_and_independent_validation():
    result = analyze_sql("Total revenue", "sales.csv", DATA,
                         planner=lambda q, f: {"operation": "sum", "column": "revenue", "group_by": None})
    assert result["result"]["rows"][0]["result"] == 60
    assert result["validation"]["status"] == "verified"
    assert result["trace"] == ["supervisor", "sql_analyst", "validator"]

def test_grouped_query_is_explicitly_unverified():
    result = analyze_sql("Revenue by region", "sales.csv", DATA,
                         planner=lambda q, f: {"operation": "sum", "column": "revenue", "group_by": "region"})
    assert result["result"]["row_count"] == 2
    assert result["validation"]["status"] == "not_verified"

def test_invalid_column_rejected():
    with pytest.raises(AnalyticsError):
        analyze_sql("Total revenue", "sales.csv", DATA,
                    planner=lambda q, f: {"operation": "sum", "column": "secret", "group_by": None})
