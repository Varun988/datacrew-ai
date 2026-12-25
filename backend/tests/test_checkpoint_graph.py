"""Offline checkpoint state test with no PostgreSQL or LLM dependency."""
from langgraph.checkpoint.memory import InMemorySaver
from scripts.checkpoint_demo import build_graph

def test_checkpoint_snapshot():
    saver = InMemorySaver()
    graph = build_graph(saver)
    config = {'configurable': {'thread_id': 'offline-test'}}
    output = graph.invoke({'question': 'Inspect'}, config=config)
    assert output['trace'] == ['supervisor', 'discovery']
    assert graph.get_state(config).values['result'] == 'Checkpoint persistence verified'
    assert graph.get_state(config).next == ()
