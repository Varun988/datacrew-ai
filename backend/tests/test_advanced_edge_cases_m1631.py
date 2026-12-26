"""M16.3.1 diagnostic edge-case tests. No live Groq or Render calls."""
import pandas as pd
import pytest
from backend.app.services.advanced_sql import execute_advanced
from backend.app.agents.advanced_sql_workflow import validate_advanced
from backend.app.services.advanced_sql_hardening import verify_returned_rows


def plan(operation="sum", order_by="metric", descending=True, limit=10):
    return {"metrics": [{"operation": operation, "column": "amount", "alias": "metric"}],
            "group_by": "category", "order_by": order_by,
            "descending": descending, "limit": limit}


def check(frame, spec):
    result = execute_advanced(frame, spec)
    assert validate_advanced(frame, spec, result)["status"] == "verified"
    assert verify_returned_rows(frame, spec, result["rows"])["status"] == "verified_rows"
    return result["rows"]


@pytest.mark.parametrize("operation", ["sum", "avg", "min", "max", "count"])
def test_fractional_metrics_and_nulls(operation):
    frame = pd.DataFrame({"category": ["A", "A", "B", "B", "C"],
                          "amount": [0.1, 0.2, 0.3, None, None]})
    rows = check(frame, plan(operation=operation))
    assert len(rows) == 3


def test_null_group_and_null_metric_sort_last():
    frame = pd.DataFrame({"category": ["B", None, "A", "C"],
                          "amount": [5.0, 9.0, 5.0, None]})
    rows = check(frame, plan(limit=4))
    assert [r["category"] if "category" in r else r["group_value"] for r in rows] == [None, "A", "B", "C"]


def test_integer_group_order_without_metric_order():
    frame = pd.DataFrame({"category": [10, 2, 1], "amount": [1.0, 1.0, 1.0]})
    rows = check(frame, plan(order_by=None, limit=2))
    assert [r["group_value"] for r in rows] == [1, 2]


def test_topn_boundary_with_tied_metric():
    frame = pd.DataFrame({"category": ["Z", "B", "A", "C"],
                          "amount": [20.0, 10.0, 10.0, 1.0]})
    rows = check(frame, plan(limit=2, descending=False))
    assert [r["group_value"] for r in rows] == ["C", "A"]


def test_datetime_group_keys():
    frame = pd.DataFrame({"category": pd.to_datetime(["2026-01-02", "2026-01-01", "2026-01-03"]),
                          "amount": [2.0, 1.0, 3.0]})
    rows = check(frame, plan(order_by=None, limit=2))
    assert len(rows) == 2


def test_no_group_scalar_all_null_sum():
    frame = pd.DataFrame({"category": ["A", "B"], "amount": [None, None]}, dtype=object)
    frame["amount"] = frame["amount"].astype(float)
    spec = {**plan(), "group_by": None}
    rows = check(frame, spec)
    assert len(rows) == 1
    assert rows[0]["metric"] is None
