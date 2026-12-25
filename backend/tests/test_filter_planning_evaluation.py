import pytest
from backend.app.services.filter_planning_evaluation import (
    PlanningCase, benchmark_cases, evaluate_planner, sample_frame, score_plan,
)


def test_exact_plan_matches():
    case = benchmark_cases()[1]
    assert score_plan(case.expected, case.expected)["passed"]


def test_wrong_filter_value_is_detected():
    case = benchmark_cases()[1]
    wrong = {"tasks": ["sql_analyst"], "sql": dict(case.expected["sql"])}
    wrong["sql"]["filters"] = [{"column": "region", "operator": "eq", "value": "South"}]
    outcome = score_plan(wrong, case.expected)
    assert not outcome["passed"]
    assert not outcome["fields"]["filters"]


def test_grouping_is_not_equivalent_to_filtering():
    case = benchmark_cases()[1]
    wrong = {"tasks": ["sql_analyst"], "sql": {**case.expected["sql"],
             "group_by": "region", "filters": []}}
    assert not score_plan(wrong, case.expected)["sql_plan_correct"]


def test_filter_order_is_ignored_but_types_are_not():
    case = benchmark_cases()[4]
    reordered = {"tasks": ["sql_analyst"], "sql": {**case.expected["sql"],
                 "filters": list(reversed(case.expected["sql"]["filters"]))}}
    assert score_plan(reordered, case.expected)["passed"]
    changed = {"tasks": ["sql_analyst"], "sql": {**case.expected["sql"],
               "filters": [{"column": "product", "value": 1},
                           {"column": "region", "value": "North"}]}}
    assert not score_plan(changed, case.expected)["passed"]


def test_invalid_operator_is_rejected():
    case = benchmark_cases()[1]
    bad = {"tasks": ["sql_analyst"], "sql": {**case.expected["sql"],
           "filters": [{"column": "region", "operator": "contains", "value": "North"}]}}
    assert not score_plan(bad, case.expected)["passed"]


def test_report_records_failures_without_hiding_them():
    cases = benchmark_cases()[:2]
    def planner(question, frame):
        if "North" in question:
            raise RuntimeError("Model unavailable")
        return cases[0].expected
    report = evaluate_planner(planner, cases, sample_frame())
    assert report["total"] == 2 and report["passed"] == 1
    assert report["pass_rate"] == 0.5
    assert "Model unavailable" in report["cases"][1]["error"]


def test_empty_suite_rejected():
    with pytest.raises(ValueError):
        evaluate_planner(lambda q, f: {}, [], sample_frame())
