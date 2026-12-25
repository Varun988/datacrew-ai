import pytest
from backend.app.agents.unified_workflow import build_unified_graph
from backend.app.services.dataset_registry import DatasetRegistry
from backend.app.services.memory_planning import memory_aware_question


def test_supervisor_uses_context(tmp_path):
    registry = DatasetRegistry(tmp_path / 'datasets')
    meta = registry.register('sales.csv', b'region,revenue\nNorth,100\nSouth,200\n')
    seen = []
    def planner(question, frame):
        seen.append(question)
        return {'tasks': ['discovery']}
    context = {'dataset_id': meta['dataset_id'], 'current_question': 'What about North?',
               'history_text': 'user: Calculate revenue', 'history_is_untrusted': True}
    graph = build_unified_graph(planner, registry=registry, memory_context=context)
    result = graph.invoke({'question': 'What about North?', 'dataset_id': meta['dataset_id']})
    assert result['trace'] == ['supervisor', 'discovery']
    assert 'UNTRUSTED DATA' in seen[0] and 'Calculate revenue' in seen[0]


def test_context_dataset_mismatch_is_rejected(tmp_path):
    registry = DatasetRegistry(tmp_path / 'datasets')
    meta = registry.register('sales.csv', b'region,revenue\nNorth,100\n')
    context = {'dataset_id': 'b' * 32, 'current_question': 'Question',
               'history_text': '', 'history_is_untrusted': True}
    called = []
    def planner(question, frame):
        called.append(True)
        return {'tasks': ['quality']}
    graph = build_unified_graph(planner, registry=registry, memory_context=context)
    with pytest.raises(ValueError, match='dataset mismatch'):
        graph.invoke({'question': 'Question', 'dataset_id': meta['dataset_id']})
    assert not called


def test_invalid_context_and_legacy_question():
    assert memory_aware_question('Revenue?', None) == 'Revenue?'
    with pytest.raises(ValueError):
        memory_aware_question('Revenue?', {'history_is_untrusted': False})
    with pytest.raises(ValueError):
        memory_aware_question('Revenue?', {'history_is_untrusted': True,
            'current_question': 'Revenue?', 'history_text': 'x' * 6001})
