from backend.app.services.expanded_agent_benchmark import expanded_cases, evaluate_expanded
from backend.app.services.llm_resilience import provider_error_code


def test_statistics_mean_equivalence():
    case = next(i for i in expanded_cases() if i["case"].name == "average_revenue")
    actual = {"tasks": ["statistics"], "sql": None, "statistics": {"operation": "mean", "column": "revenue", "second_column": None}}
    result = evaluate_expanded(lambda q,f: actual, [case])
    assert result["passed"] == 1
    assert result["cases"][0]["accepted_alternative"] == "statistics.mean"
    assert result["cases"][0]["sql_plan_correct"] is None


def test_wrong_statistics_column_rejected():
    case = next(i for i in expanded_cases() if i["case"].name == "average_revenue")
    actual = {"tasks": ["statistics"], "sql": None, "statistics": {"operation": "mean", "column": "quantity", "second_column": None}}
    result = evaluate_expanded(lambda q,f: actual, [case])
    assert result["passed"] == 0 and result["planning_failures"] == 1


def test_provider_failure_separated():
    class PlannerUnavailable(Exception):
        pass
    def planner(q,f):
        raise PlannerUnavailable("sanitized")
    result = evaluate_expanded(planner, expanded_cases()[:1])
    assert result["provider_failures"] == 1 and result["planning_failures"] == 0


def test_provider_code_sanitized():
    class E(Exception):
        body = {"error": {"code": "tool_use_failed", "message": "SECRET"}}
    assert provider_error_code(E()) == "tool_use_failed"
    class Bad(Exception):
        body = {"error": {"code": "unsafe@secret"}}
    assert provider_error_code(Bad()) is None
