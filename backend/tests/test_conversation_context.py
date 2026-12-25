"""Offline tests with fake stores, no PostgreSQL or Groq."""
from uuid import uuid4
import pytest
from backend.app.services.conversation_context import ConversationContext


class Sessions:
    def __init__(self, dataset_id='a' * 32):
        self.dataset_id = dataset_id
        self.calls = []
    def get_dataset_id(self, session_id):
        self.calls.append(session_id)
        return self.dataset_id


class Memory:
    def __init__(self, turns):
        self.turns = turns
        self.calls = []
    def recent(self, session_id, limit):
        self.calls.append((session_id, limit))
        return self.turns[-limit:]


def test_context_binds_dataset_and_history():
    session_id = str(uuid4())
    sessions = Sessions()
    memory = Memory([{'role': 'user', 'content': 'Calculate revenue'},
                     {'role': 'assistant', 'content': 'Recorded revenue is 300'}])
    result = ConversationContext(sessions, memory).retrieve(session_id, 'What about North?')
    assert result['dataset_id'] == 'a' * 32
    assert result['current_question'] == 'What about North?'
    assert result['history_text'] == 'user: Calculate revenue\nassistant: Recorded revenue is 300'
    assert result['history_is_untrusted'] is True
    assert memory.calls == [(session_id, 10)]


def test_context_respects_budget_and_recent_turns():
    session_id = str(uuid4())
    memory = Memory([{'role': 'user', 'content': 'Earlier message'},
                     {'role': 'assistant', 'content': 'Older response'},
                     {'role': 'user', 'content': 'Latest'}])
    result = ConversationContext(Sessions(), memory).retrieve(session_id, 'Continue', limit=2, max_chars=13)
    assert result['history_text'] == 'user: Latest'
    assert result['history'] == [{'role': 'user', 'content': 'Latest'}]


def test_rejects_invalid_question_before_database_access():
    sessions = Sessions()
    memory = Memory([])
    service = ConversationContext(sessions, memory)
    with pytest.raises(ValueError):
        service.retrieve(str(uuid4()), '')
    with pytest.raises(ValueError):
        service.retrieve(str(uuid4()), 'x' * 1001)
    with pytest.raises(ValueError):
        service.retrieve(str(uuid4()), 'Valid', limit=0)
    assert sessions.calls == []


def test_missing_session_error_propagates():
    class Missing:
        def get_dataset_id(self, session_id):
            raise LookupError('not found')
    with pytest.raises(LookupError):
        ConversationContext(Missing(), Memory([])).retrieve(str(uuid4()), 'Question')
