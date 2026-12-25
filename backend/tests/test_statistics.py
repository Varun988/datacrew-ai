"""Statistical agent regression tests, all offline."""
import pandas as pd
import pytest
from backend.app.services.statistics import calculate, StatisticsError
from backend.app.agents.unified_workflow import run_unified

DATA = b"revenue,quantity\n10,1\n20,2\n30,3\n"

def test_mean():
    assert calculate(pd.DataFrame({"x": [10, 20, 30]}), "mean", "x")["value"] == 20

def test_correlation():
    result = calculate(pd.DataFrame({"x": [1, 2, 3], "y": [2, 4, 6]}),
                       "correlation", "x", "y")
    assert result["value"] == pytest.approx(1.0)

def test_nonnumeric_rejected():
    with pytest.raises(StatisticsError):
        calculate(pd.DataFrame({"x": ["a", "b"]}), "mean", "x")

def test_unified_statistics_route():
    result = run_unified("Calculate average revenue", "sales.csv", DATA,
        planner=lambda q, f: {"tasks": ["statistics"], "sql": None,
                              "statistics": {"operation": "mean", "column": "revenue", "second_column": None}})
    assert result["statistics"]["value"] == 20
    assert result["trace"] == ["supervisor", "statistics"]
