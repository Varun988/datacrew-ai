"""Bounded PostgreSQL conversation history; not LangGraph checkpoints.

Single-user development component. Add authentication, tenant ownership,
retention, and privacy controls before exposing through an API.
"""
from __future__ import annotations
from uuid import UUID
import psycopg

MAX_CONTENT_CHARS = 4000
MAX_HISTORY_TURNS = 20
SCHEMA = """
CREATE TABLE IF NOT EXISTS datacrew_conversation_turns (
    id BIGSERIAL PRIMARY KEY,
    session_id UUID NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_datacrew_turns_session
    ON datacrew_conversation_turns (session_id, id DESC);
"""


def validate_session_id(value: str) -> str:
    if not isinstance(value, str):
        raise ValueError('session_id must be a UUID string')
    try:
        return str(UUID(value))
    except (ValueError, AttributeError) as exc:
        raise ValueError('Invalid session_id') from exc


def validate_turn(role: str, content: str) -> None:
    if role not in ('user', 'assistant'):
        raise ValueError('role must be user or assistant')
    if not isinstance(content, str) or not content.strip() or len(content) > MAX_CONTENT_CHARS:
        raise ValueError('content must be 1 to 4000 characters')


def format_context(turns: list[dict], max_chars: int = 6000) -> str:
    """Format recent turns without silently including an unbounded history."""
    if not isinstance(max_chars, int) or max_chars < 1 or max_chars > 20000:
        raise ValueError('max_chars must be 1 to 20000')
    lines = []
    budget = max_chars
    for turn in reversed(turns[-MAX_HISTORY_TURNS:]):
        role, content = turn['role'], turn['content']
        validate_turn(role, content)
        line = role + ': ' + content.replace('\r', ' ').replace('\n', ' ')
        if len(line) + 1 > budget:
            break
        lines.append(line)
        budget -= len(line) + 1
    return '\n'.join(reversed(lines))


class ConversationMemory:
    def __init__(self, database_url: str):
        if not database_url:
            raise ValueError('DATABASE_URL required')
        self.database_url = database_url

    def setup(self) -> None:
        with psycopg.connect(self.database_url) as conn:
            conn.execute(SCHEMA)

    def append(self, session_id: str, role: str, content: str) -> None:
        session_id = validate_session_id(session_id)
        validate_turn(role, content)
        with psycopg.connect(self.database_url) as conn:
            conn.execute(
                'INSERT INTO datacrew_conversation_turns (session_id, role, content) VALUES (%s, %s, %s)',
                (session_id, role, content),
            )

    def recent(self, session_id: str, limit: int = 10) -> list[dict]:
        session_id = validate_session_id(session_id)
        if not isinstance(limit, int) or not 1 <= limit <= MAX_HISTORY_TURNS:
            raise ValueError('limit must be 1 to 20')
        with psycopg.connect(self.database_url) as conn:
            rows = conn.execute(
                'SELECT role, content FROM datacrew_conversation_turns '
                'WHERE session_id = %s ORDER BY id DESC LIMIT %s',
                (session_id, limit),
            ).fetchall()
        return [{'role': role, 'content': content} for role, content in reversed(rows)]

    def delete_session(self, session_id: str) -> int:
        session_id = validate_session_id(session_id)
        with psycopg.connect(self.database_url) as conn:
            cursor = conn.execute('DELETE FROM datacrew_conversation_turns WHERE session_id = %s', (session_id,))
            return cursor.rowcount
