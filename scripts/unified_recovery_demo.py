"""Demonstrate resume after a controlled pause using PostgreSQL.
Run: uv run python -m scripts.unified_recovery_demo
"""
from pathlib import Path
from uuid import uuid4
from langgraph.checkpoint.postgres import PostgresSaver
from backend.app.agents.unified_workflow import build_unified_graph
from backend.app.services.dataset_registry import DatasetRegistry
from scripts.unified_postgres_demo import database_url, planner


def main():
    registry = DatasetRegistry(Path('.datacrew/datasets'))
    meta = registry.register('recovery_demo.csv', b'region,revenue\nNorth,100\nSouth,200\n')
    config = {'configurable': {'thread_id': str(uuid4())}, 'recursion_limit': 20}

    with PostgresSaver.from_conn_string(database_url()) as saver:
        saver.setup()
        graph = build_unified_graph(planner, registry=registry, checkpointer=saver,
                                    interrupt_before=['quality'])
        graph.invoke({'question': 'Profile and check quality', 'dataset_id': meta['dataset_id']}, config=config)
        paused = graph.get_state(config)
        assert paused.next == ('quality',), paused.next
        assert paused.values['trace'] == ['supervisor', 'discovery']
        assert 'frame' not in paused.values

    # Reconnect and compile without a breakpoint; resume pending Quality node.
    with PostgresSaver.from_conn_string(database_url()) as saver:
        graph = build_unified_graph(planner, registry=registry, checkpointer=saver)
        output = graph.invoke(None, config=config)
        final = graph.get_state(config)
        assert output['trace'] == ['supervisor', 'discovery', 'quality']
        assert final.next == ()
        assert 'frame' not in final.values
        print({'thread_id': config['configurable']['thread_id'],
               'paused_before': 'quality', 'trace_at_pause': paused.values['trace'],
               'trace_after_resume': output['trace'], 'resume_success': True,
               'contains_dataframe': 'frame' in final.values})

if __name__ == '__main__':
    main()
