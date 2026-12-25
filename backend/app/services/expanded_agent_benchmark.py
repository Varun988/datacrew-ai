"""40 curated, synthetic-schema agent planning benchmarks with honest scoring scope."""
from dataclasses import dataclass
from backend.app.services.filter_planning_evaluation import PlanningCase, score_plan, sample_frame


def sql_plan(operation="sum", column="revenue", group_by=None, filters=None):
    return {"tasks": ["sql_analyst"], "sql": {
        "operation": operation, "column": column, "group_by": group_by,
        "filters": filters or []}}


def eq(column, value):
    return {"column": column, "operator": "eq", "value": value}


def expanded_cases():
    cases = []
    def add(name, question, plan, scope="sql_plan"):
        cases.append({"case": PlanningCase(name, question, plan), "scope": scope})
    # 6 baseline aggregation questions.
    for name, question, op, col in [
        ("total_revenue", "Calculate total revenue", "sum", "revenue"),
        ("average_revenue", "Calculate average revenue", "avg", "revenue"),
        ("minimum_revenue", "Find minimum revenue", "min", "revenue"),
        ("maximum_revenue", "Find maximum revenue", "max", "revenue"),
        ("count_rows", "Count all records", "count", None),
        ("count_revenue", "Count non-missing revenue values", "count", "revenue"),
    ]:
        add(name, question, sql_plan(op, col))
    # 8 equality filters.
    for region in ("North", "South", "East", "West"):
        add("revenue_" + region.lower(), "Calculate total revenue for " + region + " region",
            sql_plan(filters=[eq("region", region)]))
    for product in ("A", "B"):
        add("revenue_product_" + product.lower(), "Calculate total revenue for product " + product,
            sql_plan(filters=[eq("product", product)]))
        add("average_product_" + product.lower(), "Calculate average revenue for product " + product,
            sql_plan("avg", filters=[eq("product", product)]))
    # 6 grouped aggregates.
    for group in ("region", "product"):
        for op, phrase in (("sum", "total"), ("avg", "average"), ("count", "count of non-missing")):
            add(op + "_by_" + group, "Show " + phrase + " revenue by " + group,
                sql_plan(op, "revenue", group))
    # 6 combinations of two filters.
    for region, product in (("North", "A"), ("North", "B"), ("South", "A"),
                            ("South", "B"), ("East", "A"), ("West", "B")):
        add("combined_" + region.lower() + "_" + product.lower(),
            "Calculate total revenue for product " + product + " in " + region + " region",
            sql_plan(filters=[eq("product", product), eq("region", region)]))
    # 6 filtered grouped questions.
    for region in ("North", "South", "East"):
        add("by_product_in_" + region.lower(), "Show total revenue by product for " + region + " region",
            sql_plan(group_by="product", filters=[eq("region", region)]))
    for product in ("A", "B"):
        add("by_region_product_" + product.lower(), "Show total revenue by region for product " + product,
            sql_plan(group_by="region", filters=[eq("product", product)]))
    add("average_by_product_north", "Show average revenue by product for North region",
        sql_plan("avg", group_by="product", filters=[eq("region", "North")]))
    # 8 routing-only cases; non-SQL tool arguments are not scored here.
    for name, question, task in [
        ("discover_columns", "List dataset columns", "discovery"),
        ("discover_structure", "Describe dataset structure", "discovery"),
        ("quality_missing", "Check for missing values", "quality"),
        ("quality_nulls", "Report null values by column", "quality"),
        ("stats_median", "Calculate median revenue", "statistics"),
        ("stats_correlation", "Calculate correlation between revenue and quantity", "statistics"),
        ("chart_histogram", "Create a histogram of revenue", "visualization"),
        ("chart_scatter", "Create a scatter chart of quantity versus revenue", "visualization"),
    ]:
        add(name, question, {"tasks": [task], "sql": None}, "routing_only")
    assert len(cases) == 40
    return cases


def _acceptable_alternative(case_name, actual):
    if case_name != "average_revenue" or not isinstance(actual, dict):
        return None
    stats = actual.get("statistics")
    if (actual.get("tasks") == ["statistics"] and actual.get("sql") is None
            and isinstance(stats, dict) and stats.get("operation") == "mean"
            and stats.get("column") == "revenue" and stats.get("second_column") is None):
        return "statistics.mean"
    return None


def evaluate_expanded(planner, items, frame=None):
    """Each item is evaluated independently; report exact failure fields and scope."""
    frame = sample_frame() if frame is None else frame
    rows = []
    for item in items:
        case, scope = item["case"], item["scope"]
        try:
            actual = planner(case.question, frame.copy())
            result = score_plan(actual, case.expected)
            alternative = _acceptable_alternative(case.name, actual)
            # score_plan compares tasks for routing-only cases, but not other tool arguments.
            passed = (result["passed"] or alternative is not None) if scope == "sql_plan" else result["task_correct"]
            row = {"name": case.name, "scope": scope, "passed": passed,
                   "task_correct": result["task_correct"],
                   "sql_plan_correct": (result["sql_plan_correct"] if alternative is None else None) if scope == "sql_plan" else None,
                   "fields": (result["fields"] if alternative is None else None) if scope == "sql_plan" else None,
                   "accepted_alternative": alternative, "failure_kind": None if passed else "planning_error",
                   "error_type": None}
        except Exception as exc:
            row = {"name": case.name, "scope": scope, "passed": False,
                   "task_correct": False, "sql_plan_correct": None,
                   "fields": None, "accepted_alternative": None,
                   "failure_kind": "provider_error" if type(exc).__name__ == "PlannerUnavailable" else "evaluation_error",
                   "error_type": type(exc).__name__}
        rows.append(row)
    count = len(rows)
    if not count:
        raise ValueError("No cases selected")
    return {"total": count, "passed": sum(r["passed"] for r in rows),
            "pass_rate": sum(r["passed"] for r in rows) / count,
            "sql_plan_cases": sum(r["scope"] == "sql_plan" for r in rows),
            "routing_only_cases": sum(r["scope"] == "routing_only" for r in rows),
            "provider_failures": sum(r["failure_kind"] == "provider_error" for r in rows),
            "planning_failures": sum(r["failure_kind"] == "planning_error" for r in rows),
            "cases": rows}
