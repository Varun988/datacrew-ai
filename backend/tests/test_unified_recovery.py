"""Controlled interruption and resume of the real unified LangGraph."""
from langgraph.checkpoint.memory import InMemorySaver
from backend.app.agents.unified_workflow import build_unified_graph
from backend.app.services.dataset_registry import DatasetRegistry


def test_resume_skips_completed_discovery(tmp_path):
    registry = DatasetRegistry(tmp_path / 'datasets')
    meta = registry.register('sales.csv', b'region,revenue\nNorth,100\nSouth,200\n')
    calls = []

    def planner(question, frame):
        calls.append('planner')
        return {'tasks': ['discovery', 'quality'], 'sql': None,
                'statistics': None, 'visualization': None}

    saver = InMemorySaver()
    config = {'configurable': {'thread_id': 'recovery-offline'}, 'recursion_limit': 20}
    paused = build_unified_graph(planner, registry=registry, checkpointer=saver,
                                 interrupt_before=['quality'])
    paused.invoke({'question': 'Check dataset', 'dataset_id': meta['dataset_id']}, config=config)
    snapshot = paused.get_state(config)
    assert snapshot.next == ('quality',), snapshot.next
    assert snapshot.values['trace'] == ['supervisor', 'discovery']
    assert 'frame' not in snapshot.values
    assert calls == ['planner']

    # Rebuild graph with same saver, as would happen after restarting a process.
    resumed = build_unified_graph(planner, registry=registry, checkpointer=saver)
    output = resumed.invoke(None, config=config)
    assert output['trace'] == ['supervisor', 'discovery', 'quality']
    assert output['quality']['total_missing'] == 0
    assert resumed.get_state(config).next == ()
    assert calls == ['planner']  # Supervisor was not executed twice.
