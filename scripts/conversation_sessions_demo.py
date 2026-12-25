"""PostgreSQL session-to-dataset binding demonstration, no LLM usage."""
from pathlib import Path
from backend.app.services.conversation_sessions import ConversationSessions, SessionNotFound
from backend.app.services.dataset_registry import DatasetRegistry
from scripts.unified_postgres_demo import database_url


def main():
    registry = DatasetRegistry(Path('.datacrew/datasets'))
    metadata = registry.register('session_demo.csv', b'region,revenue\nNorth,100\n')
    store = ConversationSessions(database_url(), registry)
    store.setup()
    session_id = store.create(metadata['dataset_id'])
    reopened = ConversationSessions(database_url(), registry)
    assert reopened.get_dataset_id(session_id) == metadata['dataset_id']
    assert reopened.delete(session_id)
    try:
        reopened.get_dataset_id(session_id)
    except SessionNotFound:
        pass
    else:
        raise AssertionError('Deleted session was still available')
    print({'session_id': session_id, 'dataset_id': metadata['dataset_id'],
           'binding_restored': True, 'session_deleted': True})

if __name__ == '__main__':
    main()
