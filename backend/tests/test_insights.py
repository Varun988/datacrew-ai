"""Offline Insights Agent tests, no Groq calls."""
from backend.app.agents.unified_workflow import run_unified
import backend.app.agents.unified_workflow as workflow

DATA = b"region,revenue\nNorth,10\nSouth,20\nNorth,30\n"

def test_insights_follow_sql_validation(monkeypatch):
    observed = []
    def fake_insights(evidence):
        observed.append(evidence)
        return {"summary": "Revenue total is 60.", "findings": ["Total revenue: 60"], "caveats": []}
    monkeypatch.setattr(workflow, "generate_insights", fake_insights)
    plan = {"tasks": ["insights", "sql_analyst"],
            "sql": {"operation": "sum", "column": "revenue", "group_by": None},
            "statistics": None, "visualization": None}
    result = run_unified("Summarize total revenue", "sales.csv", DATA,
                         planner=lambda q, f: plan)
    assert result["trace"] == ["supervisor", "sql_analyst", "validator", "insights"]
    assert observed[0]["validation"]["status"] == "verified"
    assert result["insights"]["summary"] == "Revenue total is 60."

def test_insights_without_metrics(monkeypatch):
    monkeypatch.setattr(workflow, "generate_insights", lambda evidence: {
        "summary": "Only dataset structure is available.", "findings": [],
        "caveats": ["No numerical analysis provided"]})
    plan = {"tasks": ["discovery", "insights"], "sql": None,
            "statistics": None, "visualization": None}
    result = run_unified("Describe this dataset", "sales.csv", DATA,
                         planner=lambda q, f: plan)
    assert result["trace"] == ["supervisor", "discovery", "insights"]
