"""Supervisor -> SQL analyst -> validation agent over one uploaded dataset."""
from io import BytesIO
from pathlib import Path
from typing import Callable, Literal, TypedDict
import math
import pandas as pd
from pydantic import BaseModel
from langgraph.graph import StateGraph, START, END
from backend.app.services.analytics import AnalyticsError, run_aggregate
from backend.app.services.ingestion import DatasetError, MAX_BYTES

class QueryPlan(BaseModel):
    operation: Literal["count", "sum", "avg", "min", "max"]
    column: str | None = None
    group_by: str | None = None

class SQLState(TypedDict, total=False):
    question: str
    frame: pd.DataFrame
    plan: dict
    result: dict
    validation: dict
    trace: list[str]

def read_dataset(filename: str, data: bytes) -> pd.DataFrame:
    ext = Path(filename).suffix.lower()
    if ext not in {".csv", ".xlsx"} or not data or len(data) > MAX_BYTES:
        raise DatasetError("Expected a nonempty CSV or XLSX of at most 10 MiB")
    try:
        if ext == ".csv":
            frame = pd.read_csv(BytesIO(data), nrows=100001)
        else:
            frame = pd.read_excel(BytesIO(data), engine="openpyxl", nrows=100001)
    except Exception as exc:
        raise DatasetError("Unable to parse dataset") from exc
    if frame.empty or len(frame) > 100000 or len(frame.columns) > 200:
        raise DatasetError("Dataset is empty or exceeds limits")
    if not frame.columns.is_unique:
        raise DatasetError("Duplicate column names are not supported")
    return frame

def groq_sql_planner(question: str, frame: pd.DataFrame) -> dict:
    """Send schema only, not row values, to Groq."""
    from langchain_groq import ChatGroq
    schema = [{"name": str(c), "dtype": str(frame[c].dtype)} for c in frame.columns]
    model = ChatGroq(model="openai/gpt-oss-20b", temperature=0, max_retries=1)
    plan = model.with_structured_output(QueryPlan).invoke([
        ("system", "You plan ONE simple dataset aggregation. Choose count, sum, avg, min, or max. "
         "Use only exact column names from the schema. Use group_by for 'by region' or similar. "
         "For row counts set column=null. Do not invent columns."),
        ("human", f"Schema: {schema}\nQuestion: {question}"),
    ])
    return plan.model_dump()

def build_sql_workflow(planner: Callable[[str, pd.DataFrame], dict] = groq_sql_planner):
    def supervisor(state: SQLState) -> dict:
        plan = QueryPlan.model_validate(planner(state["question"], state["frame"]))
        return {"plan": plan.model_dump(), "trace": ["supervisor"]}

    def sql_analyst(state: SQLState) -> dict:
        plan = state["plan"]
        result = run_aggregate(state["frame"], **plan)
        return {"result": result, "trace": state["trace"] + ["sql_analyst"]}

    def validator(state: SQLState) -> dict:
        """Independently recompute ungrouped results with pandas."""
        plan, frame = state["plan"], state["frame"]
        if plan["group_by"] is not None:
            return {"validation": {"status": "not_verified", "reason": "Grouped validation pending"},
                    "trace": state["trace"] + ["validator"]}
        op, col = plan["operation"], plan["column"]
        if op == "count":
            expected = len(frame) if col is None else int(frame[col].count())
        else:
            series = frame[col]
            expected = {"sum": series.sum, "avg": series.mean,
                        "min": series.min, "max": series.max}[op]()
        actual = state["result"]["rows"][0]["result"]
        if pd.isna(expected) and actual is None:
            verified = True
        else:
            verified = actual is not None and math.isclose(float(expected), float(actual), rel_tol=1e-9, abs_tol=1e-9)
        return {"validation": {"status": "verified" if verified else "mismatch"},
                "trace": state["trace"] + ["validator"]}

    graph = StateGraph(SQLState)
    graph.add_node("supervisor", supervisor)
    graph.add_node("sql_analyst", sql_analyst)
    graph.add_node("validator", validator)
    graph.add_edge(START, "supervisor")
    graph.add_edge("supervisor", "sql_analyst")
    graph.add_edge("sql_analyst", "validator")
    graph.add_edge("validator", END)
    return graph.compile()

def analyze_sql(question: str, filename: str, data: bytes, planner=groq_sql_planner) -> dict:
    frame = read_dataset(filename, data)
    output = build_sql_workflow(planner).invoke({"question": question, "frame": frame})
    return {"question": question, "plan": output["plan"], "result": output["result"],
            "validation": output["validation"], "trace": output["trace"]}
