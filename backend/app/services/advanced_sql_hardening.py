"""Independent verification of returned advanced SQL metrics."""
import math
import pandas as pd

class AdvancedSQLResultError(ValueError):
    pass

def verify_returned_rows(frame, plan, rows):
    if not isinstance(plan, dict) or not isinstance(rows, list):
        raise AdvancedSQLResultError("Invalid advanced SQL result structure")
    metrics = plan.get("metrics")
    group = plan.get("group_by")
    if not isinstance(metrics, list) or not metrics:
        raise AdvancedSQLResultError("Missing metrics")
    if group is not None and group not in frame.columns:
        raise AdvancedSQLResultError("Unknown grouping column")
    if group is None and len(rows) != 1:
        raise AdvancedSQLResultError("Expected one scalar row")
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            raise AdvancedSQLResultError("Invalid result row")
        if group is not None:
            value = row.get("group_value")
            token = repr(value)
            if token in seen:
                raise AdvancedSQLResultError("Duplicate group")
            seen.add(token)
            subset = frame.loc[frame[group].isna()] if value is None else frame.loc[frame[group].eq(value)]
            if subset.empty:
                raise AdvancedSQLResultError("Unknown group")
        else:
            subset = frame
        for metric in metrics:
            if not isinstance(metric, dict):
                raise AdvancedSQLResultError("Invalid metric")
            operation, column, alias = metric.get("operation"), metric.get("column"), metric.get("alias")
            if not isinstance(alias, str) or alias not in row:
                raise AdvancedSQLResultError("Missing metric alias")
            if operation == "count":
                if column is not None and column not in frame.columns:
                    raise AdvancedSQLResultError("Unknown count column")
                expected = len(subset) if column is None else subset[column].count()
            elif operation in ("sum", "avg", "min", "max") and isinstance(column, str) and column in frame.columns:
                series = subset[column]
                expected = {"sum": series.sum, "avg": series.mean, "min": series.min, "max": series.max}[operation]()
                if operation == "sum" and series.count() == 0:
                    expected = float("nan")
            else:
                raise AdvancedSQLResultError("Unsupported metric")
            actual = row[alias]
            if pd.isna(actual) and pd.isna(expected):
                continue
            if isinstance(actual, bool) or not isinstance(actual, (int, float)):
                if actual != expected:
                    raise AdvancedSQLResultError("Metric mismatch")
            elif not math.isclose(float(actual), float(expected), rel_tol=1e-8, abs_tol=1e-8):
                raise AdvancedSQLResultError("Metric mismatch")
    # This checks returned values, NOT top-N selection correctness.
    return {"status": "verified_rows", "checked_rows": len(rows), "selection_verified": False}
