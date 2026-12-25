"""Offline baseline or optional real planner evaluation.

Run: uv run python -m scripts.filter_planning_eval_demo
Live: uv run python -m scripts.filter_planning_eval_demo --planner package.module:function
Planner must accept (question, pandas_frame) and return dict/Pydantic plan.
"""
import argparse
import importlib
import json
from backend.app.services.filter_planning_evaluation import (
    benchmark_cases, evaluate_planner, sample_frame,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--planner", help="Import path module:function; may call a real LLM")
    args = parser.parse_args()
    cases = benchmark_cases()
    if args.planner:
        module, sep, function = args.planner.partition(":")
        if not sep or not module or not function:
            parser.error("Expected --planner package.module:function")
        planner = getattr(importlib.import_module(module), function)
        mode = "user-supplied planner"
    else:
        expected = {case.question: case.expected for case in cases}
        planner = lambda question, frame: expected[question]
        mode = "offline fixture baseline (NOT model accuracy)"
    report = evaluate_planner(planner, cases, sample_frame())
    print(json.dumps({"mode": mode, **report}, indent=2))
    if report["passed"] != report["total"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
