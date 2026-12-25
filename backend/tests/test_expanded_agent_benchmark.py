from backend.app.services.expanded_agent_benchmark import expanded_cases, evaluate_expanded
from backend.app.services.filter_planning_evaluation import sample_frame


def test_40_cases_and_scoring_scope():
    items = expanded_cases()
    assert len(items) == 40
    assert sum(i["scope"] == "sql_plan" for i in items) == 32
    assert sum(i["scope"] == "routing_only" for i in items) == 8
    assert len({i["case"].name for i in items}) == 40


def test_offline_oracle_baseline():
    items = expanded_cases()
    expected = {i["case"].question: i["case"].expected for i in items}
    report = evaluate_expanded(lambda q, f: expected[q], items)
    assert report["passed"] == 40 and report["pass_rate"] == 1.0


def test_wrong_filter_is_reported():
    item = next(i for i in expanded_cases() if i["case"].name == "revenue_north")
    wrong = {"tasks": ["sql_analyst"], "sql": {**item["case"].expected["sql"], "filters": []}}
    report = evaluate_expanded(lambda q, f: wrong, [item])
    assert report["passed"] == 0
    assert report["cases"][0]["fields"]["filters"] is False


def test_routing_only_is_labeled():
    item = next(i for i in expanded_cases() if i["scope"] == "routing_only")
    report = evaluate_expanded(lambda q, f: item["case"].expected, [item])
    assert report["cases"][0]["scope"] == "routing_only"
    assert report["cases"][0]["sql_plan_correct"] is None
