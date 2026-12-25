"""No Groq or PostgreSQL required: real graph + InMemorySaver + registry."""
import json
import pytest
from langgraph.checkpoint.memory import InMemorySaver
from backend.app.agents.unified_workflow import build_unified_graph
from backend.app.services.dataset_registry import DatasetRegistry, DatasetRegistryError

DATA = b'region,revenue\nNorth,100\nSouth,200\n'


def planner(question, frame):
    return {'tasks': ['discovery', 'quality', 'sql_analyst'],
            'sql': {'operation': 'sum', 'column': 'revenue', 'group_by': None},
            'statistics': None, 'visualization': None}


def test_full_sql_workflow_checkpoint_is_serializable(tmp_path):
    registry = DatasetRegistry(tmp_path / 'datasets')
    meta = registry.register('sales.csv', DATA)
    config = {'configurable': {'thread_id': 'e2e-sql'}, 'recursion_limit': 20}
    saver = InMemorySaver()
    graph = build_unified_graph(planner, registry=registry, checkpointer=saver)
    result = graph.invoke({'question': 'Total revenue', 'dataset_id': meta['dataset_id']}, config=config)
    assert result['trace'] == ['supervisor', 'discovery', 'quality', 'sql_analyst', 'validator']
    assert result['sql']['rows'][0]['result'] == 300
    assert result['validation']['status'] == 'verified'
    snapshot = graph.get_state(config)
    assert snapshot.next == ()
    assert 'frame' not in snapshot.values
    assert snapshot.values['dataset_id'] == meta['dataset_id']
    json.dumps(snapshot.values)


def test_missing_dataset_fails_instead_of_using_stale_data(tmp_path):
    registry = DatasetRegistry(tmp_path / 'datasets')
    meta = registry.register('sales.csv', DATA)
    registry.delete(meta['dataset_id'])
    graph = build_unified_graph(planner, registry=registry, checkpointer=InMemorySaver())
    config = {'configurable': {'thread_id': 'e2e-missing'}, 'recursion_limit': 20}
    with pytest.raises(FileNotFoundError):
        graph.invoke({'question': 'Total revenue', 'dataset_id': meta['dataset_id']}, config=config)


def test_corrupted_dataset_fails_integrity_check(tmp_path):
    registry = DatasetRegistry(tmp_path / 'datasets')
    meta = registry.register('sales.csv', DATA)
    registry.get_path(meta['dataset_id']).write_bytes(b'region,revenue\nNorth,999\n')
    graph = build_unified_graph(planner, registry=registry, checkpointer=InMemorySaver())
    config = {'configurable': {'thread_id': 'e2e-corrupt'}, 'recursion_limit': 20}
    with pytest.raises(DatasetRegistryError, match='checksum'):
        graph.invoke({'question': 'Total revenue', 'dataset_id': meta['dataset_id']}, config=config)
