"""Offline chart and routing tests."""
import pandas as pd
import pytest
from backend.app.services.visualization import build_chart, VisualizationError
from backend.app.agents.unified_workflow import run_unified

DATA = b"region,revenue\nNorth,10\nSouth,20\nNorth,30\n"

def test_bar_chart():
    frame = pd.DataFrame({"region": ["N", "N", "S"], "revenue": [10, 20, 5]})
    chart = build_chart(frame, "bar", "region", "revenue")
    assert chart["kind"] == "bar"
    assert chart["provenance"] == "pandas_grouped_sum_max_100"
    assert "data" in chart["plotly"]

def test_scatter_chart():
    frame = pd.DataFrame({"x": [1, 2], "y": [3, 4]})
    assert build_chart(frame, "scatter", "x", "y")["kind"] == "scatter"

def test_invalid_column():
    with pytest.raises(VisualizationError):
        build_chart(pd.DataFrame({"x": [1]}), "bar", "missing", "x")

def test_unified_visualization_route():
    plan = {"tasks": ["visualization"], "sql": None, "statistics": None,
            "visualization": {"kind": "bar", "x": "region", "y": "revenue"}}
    result = run_unified("Show revenue by region", "sales.csv", DATA,
                         planner=lambda q, f: plan)
    assert result["visualization"]["kind"] == "bar"
    assert result["trace"] == ["supervisor", "visualization"]
