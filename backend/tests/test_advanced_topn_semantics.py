"""Regression tests for independent grouped top-N verification."""
import pandas as pd
import pytest
from backend.app.services.advanced_sql import execute_advanced
from backend.app.agents.advanced_sql_workflow import validate_advanced


def plan(order_by="total", descending=True, limit=2):
    return {"metrics": [{"operation": "sum", "column": "revenue", "alias": "total"}],
            "group_by": "region", "order_by": order_by,
            "descending": descending, "limit": limit}


def data():
    return pd.DataFrame({"region": ["B", "A", "C", "D", None],
                         "revenue": [10, 10, 20, 5, 30]})


@pytest.mark.parametrize("ordering,descending,expected", [
    ("total", True, [None, "C"]),
    ("total", False, ["D", "A"]),
    (None, True, ["A", "B"]),
])
def test_grouped_topn(ordering, descending, expected):
    frame = data(); spec = plan(ordering, descending)
    result = execute_advanced(frame, spec)
    assert [row["group_value"] for row in result["rows"]] == expected
    assert validate_advanced(frame, spec, result)["status"] == "verified"


def test_wrong_topn_group_rejected():
    frame = data(); spec = plan()
    result = execute_advanced(frame, spec)
    result["rows"] = [{"group_value": "B", "total": 10},
                      {"group_value": "C", "total": 20}]
    assert validate_advanced(frame, spec, result)["status"] == "mismatch"


def test_wrong_order_and_truncation_rejected():
    frame = data(); spec = plan(limit=3)
    result = execute_advanced(frame, spec)
    result["rows"][1], result["rows"][2] = result["rows"][2], result["rows"][1]
    assert validate_advanced(frame, spec, result)["status"] == "mismatch"
    result = execute_advanced(frame, spec)
    result["rows"].pop()
    assert validate_advanced(frame, spec, result)["status"] == "mismatch"


def test_null_metric_and_numeric_group_ties():
    frame = pd.DataFrame({"region": [10, 2, 1], "revenue": [None, 5.0, 5.0]})
    spec = plan(limit=3)
    result = execute_advanced(frame, spec)
    assert [r["group_value"] for r in result["rows"]] == [1, 2, 10]
    assert validate_advanced(frame, spec, result)["status"] == "verified"


def test_ungrouped():
    frame = data(); spec = {**plan(limit=1), "group_by": None}
    result = execute_advanced(frame, spec)
    assert validate_advanced(frame, spec, result)["status"] == "verified"
