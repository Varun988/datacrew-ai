"""Verify real DuckDB calculations and guarded operations."""
import pandas as pd
import pytest
from backend.app.services.analytics import AnalyticsError, run_aggregate

@pytest.fixture
def sales():
    return pd.DataFrame({"region": ["North", "North", "South"],
                         "revenue": [0, 20, 30], "orders": [1, 2, 3]})

def test_sum_includes_zero(sales):
    result = run_aggregate(sales, "sum", "revenue")
    assert result["rows"] == [{"result": 50}]

def test_grouped_average(sales):
    result = run_aggregate(sales, "avg", "revenue", "region")
    assert result["rows"] == [{"group_value": "North", "result": 10.0},
                               {"group_value": "South", "result": 30.0}]

def test_count_rows(sales):
    assert run_aggregate(sales, "count")["rows"][0]["result"] == 3

def test_unknown_column_rejected(sales):
    with pytest.raises(AnalyticsError):
        run_aggregate(sales, "sum", "missing")

def test_arbitrary_sql_not_accepted(sales):
    with pytest.raises(AnalyticsError):
        run_aggregate(sales, "DROP TABLE dataset", "revenue")

def test_non_numeric_rejected(sales):
    with pytest.raises(AnalyticsError):
        run_aggregate(sales, "sum", "region")

def test_quoted_identifier():
    data = pd.DataFrame({'net "sales"': [5, 7]})
    assert run_aggregate(data, "sum", 'net "sales"')["rows"][0]["result"] == 12

def test_too_many_groups():
    data = pd.DataFrame({"key": [f"key{i}" for i in range(101)]})
    with pytest.raises(AnalyticsError):
        run_aggregate(data, "count", group_by="key")
