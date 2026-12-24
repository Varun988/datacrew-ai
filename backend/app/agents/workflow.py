"""LLM-planned discovery and quality workflow with explicit state handoffs."""
from typing import Callable, Literal, TypedDict
from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, START, END

class Plan(BaseModel):
    tasks: list[Literal["discovery", "quality"]] = Field(min_length=1, max_length=2)

class AgentState(TypedDict, total=False):
    question: str
    dataset_profile: dict
    tasks: list[str]
    next_task: str
    discovery: dict
    quality: dict
    trace: list[str]

def groq_planner(question: str, profile: dict) -> list[str]:
    """Model-driven task selection; no dataset values sent to the provider."""
    from langchain_groq import ChatGroq
    model = ChatGroq(model="openai/gpt-oss-20b", temperature=0, max_retries=1)
    structured = model.with_structured_output(Plan)
    result = structured.invoke([
        ("system", "You are a data analysis supervisor. Choose tasks from discovery and quality. "
                   "Choose both if the user asks for an overview. Return a valid task plan."),
        ("human", f"Question: {question}\nColumns: {[c['name'] for c in profile.get('columns', [])]}"),
    ])
    return list(dict.fromkeys(result.tasks))

def build_workflow(planner: Callable[[str, dict], list[str]] = groq_planner):
    def supervisor(state: AgentState) -> dict:
        tasks = planner(state["question"], state["dataset_profile"])
        if not tasks or any(task not in {"discovery", "quality"} for task in tasks):
            raise ValueError("Supervisor produced invalid tasks")
        tasks = list(dict.fromkeys(tasks))
        return {"tasks": tasks, "next_task": tasks[0], "trace": ["supervisor"]}

    def discovery(state: AgentState) -> dict:
        profile = state["dataset_profile"]
        return {"discovery": {"rows": profile["rows"],
                               "column_names": [c["name"] for c in profile["columns"]]},
                "trace": state["trace"] + ["discovery"]}

    def quality(state: AgentState) -> dict:
        profile = state["dataset_profile"]
        missing = {c["name"]: c["missing"] for c in profile["columns"]}
        return {"quality": {"missing_by_column": missing,
                            "total_missing": sum(missing.values())},
                "trace": state["trace"] + ["quality"]}

    def after_worker(state: AgentState) -> dict:
        completed = set(state["trace"])
        remaining = [task for task in state["tasks"] if task not in completed]
        return {"next_task": remaining[0] if remaining else "done"}

    def route(state: AgentState) -> str:
        return state["next_task"]

    graph = StateGraph(AgentState)
    graph.add_node("supervisor", supervisor)
    graph.add_node("discovery", discovery)
    graph.add_node("quality", quality)
    graph.add_node("advance", after_worker)
    graph.add_edge(START, "supervisor")
    graph.add_conditional_edges("supervisor", route, {"discovery": "discovery", "quality": "quality"})
    graph.add_edge("discovery", "advance")
    graph.add_edge("quality", "advance")
    graph.add_conditional_edges("advance", route,
                                {"discovery": "discovery", "quality": "quality", "done": END})
    return graph.compile()

def analyze(question: str, dataset_profile: dict, planner=groq_planner) -> dict:
    """Run agent workflow on an already-validated dataset profile."""
    return build_workflow(planner).invoke({"question": question,
                                           "dataset_profile": dataset_profile},
                                          config={"recursion_limit": 12})
