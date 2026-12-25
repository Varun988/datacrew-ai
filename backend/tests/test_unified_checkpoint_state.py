"""Offline checkpoint test of actual unified graph (no database or Groq required)."""
import json
from langgraph.checkpoint.memory import InMemorySaver
from backend.app.agents.unified_workflow import build_unified_graph
from backend.app.services.dataset_registry import DatasetRegistry


def test_unified_graph_checkpoint_contains_only_dataset_reference(tmp_path):
    registry = DatasetRegistry(tmp_path / 'datasets')
    meta = registry.register('sample.csv', b'region,revenue\nNorth,100\nSouth,200\n')

    def planner(question, frame):
        assert len(frame) == 2
        return {'tasks': ['discovery', 'quality'], 'sql': None,
                'statistics': None, 'visualization': None}

    config = {'configurable': {'thread_id': 'test-unified-dataset-ref'}, 'recursion_limit': 20}
    graph = build_unified_graph(planner, registry=registry, checkpointer=InMemorySaver())
    output = graph.invoke({'question': 'Check data', 'dataset_id': meta['dataset_id']}, config=config)
    snapshot = graph.get_state(config)
    assert output['trace'] == ['supervisor', 'discovery', 'quality']
    assert snapshot.values['dataset_id'] == meta['dataset_id']
    assert 'frame' not in snapshot.values
    assert not snapshot.next
    json.dumps(snapshot.values)
