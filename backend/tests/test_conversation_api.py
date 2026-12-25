"""Development API token and routing tests, no Groq or PostgreSQL."""
import os
from fastapi import FastAPI
from fastapi.testclient import TestClient
from backend.app.api import conversations


def client(monkeypatch):
    monkeypatch.setenv('DATACREW_DEV_API_TOKEN', 'test-token-with-at-least-24-chars')
    app = FastAPI()
    app.include_router(conversations.router)
    return TestClient(app)


def test_start_requires_token(monkeypatch):
    c = client(monkeypatch)
    response = c.post('/agent-analysis/conversations/start',
                      files={'file': ('sales.csv', b'region,revenue\nNorth,100\n')},
                      data={'question': 'Total revenue?'})
    assert response.status_code == 403


def test_followup_requires_token(monkeypatch):
    c = client(monkeypatch)
    response = c.post('/agent-analysis/conversations/follow-up',
                      data={'session_id': 'invalid', 'question': 'What about North?'})
    assert response.status_code == 403


def test_followup_uses_session_context(monkeypatch):
    c = client(monkeypatch)
    seen = []
    def fake_follow_up(session_id, question):
        seen.append((session_id, question))
        return {'session_id': session_id, 'status': 'completed'}
    monkeypatch.setattr(conversations, 'follow_up', fake_follow_up)
    response = c.post('/agent-analysis/conversations/follow-up',
                      headers={'X-Datacrew-Dev-Token': 'test-token-with-at-least-24-chars'},
                      data={'session_id': 'example', 'question': 'What about North?'})
    assert response.status_code == 200
    assert seen == [('example', 'What about North?')]
