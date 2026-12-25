"""Checkpoint a small JSON-only LangGraph and inspect persisted state."""
import argparse
import os
from pathlib import Path
from uuid import uuid4
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.postgres import PostgresSaver
from typing import TypedDict

class State(TypedDict, total=False):
    question: str
    trace: list[str]
    result: str

def build_graph(checkpointer):
    def plan(state: State):
        return {"trace": ["supervisor"]}
    def worker(state: State):
        return {"trace": state["trace"] + ["discovery"],
                "result": "Checkpoint persistence verified"}
    graph = StateGraph(State)
    graph.add_node("supervisor", plan)
    graph.add_node("discovery", worker)
    graph.add_edge(START, "supervisor")
    graph.add_edge("supervisor", "discovery")
    graph.add_edge("discovery", END)
    return graph.compile(checkpointer=checkpointer)

def read_database_url():
    path = Path('.env.checkpoint')
    if not path.exists():
        raise RuntimeError('Run scripts/create_checkpoint_env.py first')
    settings = dict(line.split('=', 1) for line in path.read_text().splitlines()
                    if '=' in line and not line.startswith('#'))
    return settings['DATABASE_URL']

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--thread-id', default=None)
    args = parser.parse_args()
    os.environ['LANGGRAPH_STRICT_MSGPACK'] = 'true'
    thread_id = args.thread_id or str(uuid4())
    config = {'configurable': {'thread_id': thread_id}}
    with PostgresSaver.from_conn_string(read_database_url()) as saver:
        saver.setup()
        graph = build_graph(saver)
        result = graph.invoke({'question': 'Inspect a dataset'}, config=config)
        snapshot = graph.get_state(config)
        assert result['trace'] == ['supervisor', 'discovery']
        assert snapshot.values['result'] == 'Checkpoint persistence verified'
        assert not snapshot.next
        print({'thread_id': thread_id, 'trace': result['trace'],
               'checkpoint_saved': True, 'checkpoint_next': list(snapshot.next)})

if __name__ == '__main__':
    main()
