"""Bind conversation sessions to immutable dataset IDs (single-user prototype).

Do not expose these methods publicly without authenticated ownership checks.
"""
from __future__ import annotations
from uuid import uuid4
import re
import psycopg
from backend.app.services.conversation_memory import validate_session_id

_DATASET_ID = re.compile(r'^[0-9a-f]{32}$')
SCHEMA = """
CREATE TABLE IF NOT EXISTS datacrew_conversation_sessions (
    session_id UUID PRIMARY KEY,
    dataset_id TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT valid_dataset_id CHECK (dataset_id ~ '^[0-9a-f]{32}$')
);
"""


def validate_dataset_id(value: str) -> str:
    if not isinstance(value, str) or not _DATASET_ID.fullmatch(value):
        raise ValueError('Invalid dataset_id')
    return value


class SessionNotFound(LookupError):
    pass


class ConversationSessions:
    def __init__(self, database_url: str, registry):
        if not database_url:
            raise ValueError('DATABASE_URL required')
        self.database_url = database_url
        self.registry = registry

    def setup(self) -> None:
        with psycopg.connect(self.database_url) as conn:
            conn.execute(SCHEMA)

    def create(self, dataset_id: str) -> str:
        dataset_id = validate_dataset_id(dataset_id)
        self.registry.get_metadata(dataset_id)  # Fail if dataset does not exist.
        session_id = str(uuid4())
        with psycopg.connect(self.database_url) as conn:
            conn.execute(
                'INSERT INTO datacrew_conversation_sessions (session_id, dataset_id) VALUES (%s, %s)',
                (session_id, dataset_id),
            )
        return session_id

    def get_dataset_id(self, session_id: str) -> str:
        session_id = validate_session_id(session_id)
        with psycopg.connect(self.database_url) as conn:
            row = conn.execute(
                'SELECT dataset_id FROM datacrew_conversation_sessions WHERE session_id = %s',
                (session_id,),
            ).fetchone()
        if row is None:
            raise SessionNotFound('Conversation session not found')
        dataset_id = validate_dataset_id(row[0])
        self.registry.get_metadata(dataset_id)  # Do not silently use a missing dataset.
        return dataset_id

    def delete(self, session_id: str) -> bool:
        session_id = validate_session_id(session_id)
        with psycopg.connect(self.database_url) as conn:
            result = conn.execute(
                'DELETE FROM datacrew_conversation_sessions WHERE session_id = %s',
                (session_id,),
            )
            return result.rowcount > 0
