"""Optional bridge from unified API contract to advanced SQL workflow.

Only explicitly prefixed questions opt in, and only when feature flag is true.
"""
import os

PREFIX = "advanced:"

def is_advanced_request(question: str) -> bool:
    return (os.getenv("DATACREW_ENABLE_ADVANCED_SQL", "false").lower() == "true"
            and isinstance(question, str) and question.lstrip().lower().startswith(PREFIX))

def run_advanced_unified(question: str, filename: str, data: bytes) -> dict:
    from backend.app.agents.sql_workflow import read_dataset
    from backend.app.agents.advanced_sql_workflow import run_advanced_sql
    if not is_advanced_request(question):
        raise ValueError("Advanced SQL request is not enabled")
    actual_question = question.lstrip()[len(PREFIX):].strip()
    if not actual_question:
        raise ValueError("Advanced SQL question is empty")
    frame = read_dataset(filename, data)
    result = run_advanced_sql(actual_question, frame)
    # Preserve top-level unified response keys. The advanced SQL payload has
    # multiple metric columns; the React renderer is upgraded separately.
    return {"question": actual_question, "plan": {"tasks": ["sql_analyst"], "advanced_sql": result["plan"]},
            "discovery": None, "quality": None, "sql": result["sql"],
            "statistics": None, "visualization": None, "validation": result["validation"],
            "insights": None, "trace": result["trace"], "status": result["status"]}
