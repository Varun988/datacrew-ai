"""PostgreSQL context retrieval demo using synthetic conversation turns."""
from pathlib import Path
from backend.app.services.conversation_context import ConversationContext
from backend.app.services.conversation_memory import ConversationMemory
from backend.app.services.conversation_sessions import ConversationSessions
from backend.app.services.dataset_registry import DatasetRegistry
from scripts.unified_postgres_demo import database_url


def main():
    url = database_url()
    registry = DatasetRegistry(Path('.datacrew/datasets'))
    meta = registry.register('context_demo.csv', b'region,revenue\nNorth,100\nSouth,200\n')
    sessions = ConversationSessions(url, registry)
    memory = ConversationMemory(url)
    sessions.setup()
    memory.setup()
    session_id = sessions.create(meta['dataset_id'])
    try:
        memory.append(session_id, 'user', 'Calculate total revenue')
        memory.append(session_id, 'assistant', 'Recorded revenue is 300')
        context = ConversationContext(sessions, memory).retrieve(session_id, 'What about North?')
        assert context['dataset_id'] == meta['dataset_id']
        assert len(context['history']) == 2
        assert context['current_question'] == 'What about North?'
        print({'session_id': session_id, 'dataset_id': context['dataset_id'],
               'history_turns': len(context['history']), 'question': context['current_question'],
               'context_retrieved': True, 'history_is_untrusted': context['history_is_untrusted']})
    finally:
        memory.delete_session(session_id)
        sessions.delete(session_id)

if __name__ == '__main__':
    main()
