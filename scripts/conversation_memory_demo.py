"""PostgreSQL conversation-memory smoke test with synthetic text only."""
from uuid import uuid4
from backend.app.services.conversation_memory import ConversationMemory, format_context
from scripts.unified_postgres_demo import database_url


def main():
    store = ConversationMemory(database_url())
    store.setup()
    session_id = str(uuid4())
    store.append(session_id, 'user', 'What is the recorded revenue?')
    store.append(session_id, 'assistant', 'The synthetic sample records 300 revenue units.')
    store.append(session_id, 'user', 'What about missing values?')
    reopened = ConversationMemory(database_url())
    turns = reopened.recent(session_id)
    assert [t['role'] for t in turns] == ['user', 'assistant', 'user']
    assert 'recorded revenue' in format_context(turns)
    deleted = reopened.delete_session(session_id)
    assert deleted == 3
    assert reopened.recent(session_id) == []
    print({'session_id': session_id, 'turns_restored': len(turns),
           'deleted_turns': deleted, 'memory_persistence_verified': True})

if __name__ == '__main__':
    main()
