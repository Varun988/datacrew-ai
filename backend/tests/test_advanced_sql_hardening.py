import pandas as pd
import pytest
from backend.app.services.advanced_sql_hardening import verify_returned_rows, AdvancedSQLResultError

frame = pd.DataFrame({"region": ["North", "South", "North"], "revenue": [1000, 2000, 3000]})
plan = {"group_by": "region", "limit": 1, "metrics": [
    {"operation": "sum", "column": "revenue", "alias": "total_rev"},
    {"operation": "count", "column": None, "alias": "txn_count"}]}

def test_grouped_limited_rows():
    result = verify_returned_rows(frame, plan, [{"group_value": "North", "total_rev": 4000, "txn_count": 2}])
    assert result == {"status": "verified_rows", "checked_rows": 1, "selection_verified": False}

def test_mismatch_fails_closed():
    with pytest.raises(AdvancedSQLResultError, match="Metric mismatch"):
        verify_returned_rows(frame, plan, [{"group_value": "North", "total_rev": 3000, "txn_count": 2}])

def test_unknown_group_fails_closed():
    with pytest.raises(AdvancedSQLResultError, match="Unknown group"):
        verify_returned_rows(frame, plan, [{"group_value": "East", "total_rev": 0, "txn_count": 0}])

def test_scalar_count():
    scalar = {"group_by": None, "metrics": [{"operation": "count", "column": None, "alias": "n"}]}
    assert verify_returned_rows(frame, scalar, [{"n": 3}])["checked_rows"] == 1
