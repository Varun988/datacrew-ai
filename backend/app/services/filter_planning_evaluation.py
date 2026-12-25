"""Evaluate natural-language Supervisor plans against explicit, reviewable expectations.

This evaluates plan correctness, not SQL execution or prompt-injection security.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Iterable
import pandas as pd


@dataclass(frozen=True)
class PlanningCase:
    name: str
    question: str
    expected: dict[str, Any]


def _as_dict(value: Any) -> dict[str, Any]:
    if hasattr(value, "model_dump"):
        value = value.model_dump()
    if not isinstance(value, dict):
        raise ValueError("Planner must return a dict or Pydantic model")
    return value


def _canonical_filters(raw: Any) -> list[tuple[str, str, str, str]]:
    if raw is None:
        raw = []
    if not isinstance(raw, list) or len(raw) > 3:
        raise ValueError("filters must be a list of at most three entries")
    result = []
    for entry in raw:
        entry = _as_dict(entry)
        if set(entry) - {"column", "operator", "value"}:
            raise ValueError("Unsupported filter fields")
        if not isinstance(entry.get("column"), str) or not entry["column"]:
            raise ValueError("Filter column required")
        if entry.get("operator", "eq") != "eq" or "value" not in entry:
            raise ValueError("Only explicit equality filters are supported")
        value = entry["value"]
        if value is not None and type(value) not in (str, int, float, bool):
            raise ValueError("Unsupported filter value")
        result.append((entry["column"], "eq", type(value).__name__, repr(value)))
    if len({(f[0], f[1]) for f in result}) != len(result):
        raise ValueError("Duplicate filters on a column")
    return sorted(result)


def score_plan(actual: Any, expected: dict[str, Any]) -> dict[str, Any]:
    """Exact structured-plan comparison; ignores filter ordering, not filter values."""
    actual = _as_dict(actual)
    expected = _as_dict(expected)
    tasks_ok = actual.get("tasks") == expected.get("tasks")
    actual_sql, expected_sql = actual.get("sql"), expected.get("sql")
    sql_ok = actual_sql is None and expected_sql is None
    details: dict[str, bool] = {}
    if expected_sql is not None:
        expected_sql = _as_dict(expected_sql)
        if actual_sql is None:
            details = {key: False for key in ("operation", "column", "group_by", "filters")}
        else:
            actual_sql = _as_dict(actual_sql)
            details = {key: actual_sql.get(key) == expected_sql.get(key)
                       for key in ("operation", "column", "group_by")}
            try:
                details["filters"] = (_canonical_filters(actual_sql.get("filters", [])) ==
                                      _canonical_filters(expected_sql.get("filters", [])))
            except (TypeError, ValueError):
                details["filters"] = False
        sql_ok = all(details.values())
    return {"task_correct": tasks_ok, "sql_plan_correct": sql_ok,
            "fields": details, "passed": tasks_ok and sql_ok}


def evaluate_planner(planner: Callable[[str, pd.DataFrame], Any],
                     cases: Iterable[PlanningCase], frame: pd.DataFrame) -> dict[str, Any]:
    cases = list(cases)
    if not cases:
        raise ValueError("Evaluation suite must not be empty")
    rows = []
    for case in cases:
        try:
            outcome = score_plan(planner(case.question, frame.copy()), case.expected)
            outcome.update(name=case.name, error=None)
        except Exception as exc:
            outcome = {"name": case.name, "task_correct": False,
                       "sql_plan_correct": False, "fields": {}, "passed": False,
                       "error": f"{type(exc).__name__}: {exc}"[:300]}
        rows.append(outcome)
    passed = sum(row["passed"] for row in rows)
    return {"total": len(rows), "passed": passed,
            "pass_rate": passed / len(rows), "cases": rows}


def sample_frame() -> pd.DataFrame:
    """Synthetic, non-production schema for reproducible planning tests."""
    return pd.DataFrame({"region": ["North", "South", "East", "West"],
                         "revenue": [100.0, 200.0, 300.0, 400.0],
                         "product": ["A", "B", "A", "B"]})


def benchmark_cases() -> list[PlanningCase]:
    def sql(op="sum", col="revenue", group=None, filters=None):
        return {"tasks": ["sql_analyst"], "sql": {
            "operation": op, "column": col, "group_by": group,
            "filters": filters or []}}
    return [
        PlanningCase("total_revenue", "Calculate total revenue", sql()),
        PlanningCase("north_revenue", "Calculate total revenue for North region",
                     sql(filters=[{"column": "region", "operator": "eq", "value": "North"}])),
        PlanningCase("south_revenue", "Calculate total revenue for South region",
                     sql(filters=[{"column": "region", "operator": "eq", "value": "South"}])),
        PlanningCase("revenue_by_region", "Show total revenue by region", sql(group="region")),
        PlanningCase("product_a_north", "Total revenue for product A in North region",
                     sql(filters=[{"column": "product", "operator": "eq", "value": "A"},
                                  {"column": "region", "operator": "eq", "value": "North"}])),
        PlanningCase("north_by_product", "Show North region revenue by product",
                     sql(group="product", filters=[{"column": "region", "operator": "eq", "value": "North"}])),
    ]
