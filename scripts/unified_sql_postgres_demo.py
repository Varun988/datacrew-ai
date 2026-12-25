"""PostgreSQL smoke test: Supervisor, Discovery, Quality, SQL, Validator.
Run: uv run python -m scripts.unified_sql_postgres_demo
"""
import json
from pathlib import Path
from uuid import uuid4
from langgraph.checkpoint.postgres import PostgresSaver
from backend.app.agents.unified_workflow import build_unified_graph
from backend.app.services.dataset_registry import DatasetRegistry
from scripts.unified_postgres_demo import database_url


def planner(question, frame):
    return {'tasks': ['discovery', 'quality', 'sql_analyst'],
            'sql': {'operation': 'sum', 'column': 'revenue', 'group_by': None},
            'statistics': None, 'visualization': None}


def main():
    registry = DatasetRegistry(Path('.datacrew/datasets'))
    meta = registry.register('sales.csv', b'region,revenue\nNorth,100\nSouth,200\n')
    config = {'configurable': {'thread_id': str(uuid4())}, 'recursion_limit': 20}
    with PostgresSaver.from_conn_string(database_url()) as saver:
        saver.setup()
        graph = build_unified_graph(planner, registry=registry, checkpointer=saver)
        result = graph.invoke({'question': 'Total revenue', 'dataset_id': meta['dataset_id']}, config=config)
        assert result['sql']['rows'][0]['result'] == 300
        assert result['validation']['status'] == 'verified'
    with PostgresSaver.from_conn_string(database_url()) as saver:
        graph = build_unified_graph(planner, registry=registry, checkpointer=saver)
        snapshot = graph.get_state(config)
        state = snapshot.values
        assert state['trace'] == ['supervisor', 'discovery', 'quality', 'sql_analyst', 'validator']
        assert state['dataset_id'] == meta['dataset_id']
        assert 'frame' not in state
        assert snapshot.next == ()
        json.dumps(state)
        print({'thread_id': config['configurable']['thread_id'],
               'trace': state['trace'], 'revenue': state['sql']['rows'][0]['result'],
               'validation': state['validation']['status'],
               'checkpoint_restored': True, 'contains_dataframe': False})

if __name__ == '__main__':
    main()
