"""Read-only context composition for memory-aware planning.

History is untrusted conversational data, not instructions or verified facts.
No dataset rows or API credentials are included in this context.
"""
from __future__ import annotations
from backend.app.services.conversation_memory import format_context, validate_session_id

MAX_QUESTION_CHARS = 1000
DEFAULT_TURNS = 10
DEFAULT_CONTEXT_CHARS = 6000


def validate_question(question: str) -> str:
    if not isinstance(question, str) or not question.strip() or len(question) > MAX_QUESTION_CHARS:
        raise ValueError('question must contain 1 to 1000 characters')
    return question.strip()


class ConversationContext:
    def __init__(self, sessions, memory):
        self.sessions = sessions
        self.memory = memory

    def retrieve(self, session_id: str, current_question: str,
                 limit: int = DEFAULT_TURNS, max_chars: int = DEFAULT_CONTEXT_CHARS) -> dict:
        session_id = validate_session_id(session_id)
        question = validate_question(current_question)
        if not isinstance(limit, int) or not 1 <= limit <= 20:
            raise ValueError('limit must be 1 to 20')
        if not isinstance(max_chars, int) or not 1 <= max_chars <= 20000:
            raise ValueError('max_chars must be 1 to 20000')
        # A missing/deleted dataset must stop retrieval rather than silently
        # reusing unrelated data or inventing a dataset binding.
        dataset_id = self.sessions.get_dataset_id(session_id)
        history = self.memory.recent(session_id, limit=limit)
        # Keep a bounded, explicit subset of history in both representations.
        selected = []
        remaining = max_chars
        for turn in reversed(history):
            role, content = turn['role'], turn['content']
            line = format_context([turn], max_chars=20000)
            if len(line) + 1 > remaining:
                break
            selected.append({'role': role, 'content': content})
            remaining -= len(line) + 1
        selected.reverse()
        return {
            'session_id': session_id,
            'dataset_id': dataset_id,
            'current_question': question,
            'history': selected,
            'history_text': format_context(selected, max_chars=max_chars),
            'history_is_untrusted': True,
        }
