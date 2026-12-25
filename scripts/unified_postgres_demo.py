"""Exercise the REAL unified graph with PostgreSQL checkpoint persistence.
Run: uv run python -m scripts.unified_postgres_demo
"""
import json
import os
from pathlib import Path
from uuid import uuid4
from langgraph.checkpoint.postgres import PostgresSaver
from backend.app.agents.unified_workflow import build_unified_graph
from backend.app.services.dataset_registry import DatasetRegistry


def database_url():
    path = Path('.env.checkpoint')
    if not path.is_file():
        raise RuntimeError('Missing .env.checkpoint. Run scripts/create_checkpoint_env.py first.')
    values = {}
    for line in path.read_text(encoding='utf-8').splitlines():
        if line.strip() and not line.lstrip().startswith('#') and '=' in line:
            key, value = line.split('=', 1)
            values[key.strip()] = value.strip().strip('"').strip("'")
    url = values.get('DATABASE_URL')
    if not url:
        raise RuntimeError('DATABASE_URL not found in .env.checkpoint')
    return url


def planner(question, frame):
    return {'tasks': ['discovery', 'quality'], 'sql': None,
            'statistics': None, 'visualization': None}


def main():
    os.environ.setdefault('LANGGRAPH_STRICT_MSGPACK', 'true')
    registry = DatasetRegistry(Path('.datacrew/datasets'))
    data = b'region,revenue\nNorth,100\nSouth,200\n'
    meta = registry.register('checkpoint_demo.csv', data)
    thread_id = str(uuid4())
    config = {'configurable': {'thread_id': thread_id}, 'recursion_limit': 20}
    with PostgresSaver.from_conn_string(database_url()) as saver:
        saver.setup()
        graph = build_unified_graph(planner, registry=registry, checkpointer=saver)
        result = graph.invoke({'question': 'Profile dataset and check quality',
                               'dataset_id': meta['dataset_id']}, config=config)
        assert result['trace'] == ['supervisor', 'discovery', 'quality'], result['trace']
        assert 'frame' not in result
        assert result['discovery']['rows'] == 2
    # Reopen connection and graph to verify the state is durable beyond a saver instance.
    with PostgresSaver.from_conn_string(database_url()) as saver:
        graph = build_unified_graph(planner, registry=registry, checkpointer=saver)
        snapshot = graph.get_state(config)
        values = snapshot.values
        assert values['dataset_id'] == meta['dataset_id']
        assert 'frame' not in values
        assert values['trace'] == ['supervisor', 'discovery', 'quality']
        assert not snapshot.next
        json.dumps(values)  # State should be JSON-compatible.
        print({'thread_id': thread_id, 'dataset_id': values['dataset_id'],
               'trace': values['trace'], 'checkpoint_restored': True,
               'contains_dataframe': 'frame' in values, 'checkpoint_next': snapshot.next})

if __name__ == '__main__':
    main()
