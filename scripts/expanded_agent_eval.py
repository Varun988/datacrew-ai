"""40-case offline benchmark or bounded live Groq batch.

Offline: uv run python -m scripts.expanded_agent_eval
Live: uv run python -m scripts.expanded_agent_eval --live --offset 0 --limit 5
Save: add --output .datacrew/evaluations/batch_00.json (avoid committing private reports)
"""
import argparse
import json
from pathlib import Path
from backend.app.services.expanded_agent_benchmark import expanded_cases, evaluate_expanded


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="Call real Groq Supervisor")
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--output", help="Optional local JSON report path")
    args = parser.parse_args()
    items = expanded_cases()
    if not 0 <= args.offset < len(items):
        parser.error("--offset must be between 0 and 39")
    if not 1 <= args.limit <= (5 if args.live else 40):
        parser.error("--limit must be 1..5 live or 1..40 offline")
    selected = items[args.offset:args.offset + args.limit]
    if args.live:
        from backend.app.agents.unified_workflow import groq_unified_planner
        planner = groq_unified_planner
        mode = "live_groq"
    else:
        expected = {i["case"].question: i["case"].expected for i in selected}
        planner = lambda q, f: expected[q]
        mode = "offline_oracle_NOT_model_accuracy"
    report = {"mode": mode, "offset": args.offset, **evaluate_expanded(planner, selected)}
    text = json.dumps(report, indent=2)
    print(text)
    if args.output:
        dest = Path(args.output)
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists():
            parser.error("Refusing to overwrite existing report: " + str(dest))
        dest.write_text(text + "\n", encoding="utf-8")
        print("Saved:", dest)
    if report["passed"] != report["total"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
