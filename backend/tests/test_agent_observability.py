import json
import logging
import pytest
from backend.app.services.agent_observability import LOGGER, observe_agent


def test_disabled_has_no_agent_log(monkeypatch, caplog):
    monkeypatch.delenv("DATACREW_OBSERVABILITY", raising=False)
    def node(state):
        return {"ok": True}
    with caplog.at_level(logging.INFO, logger=LOGGER.name):
        assert observe_agent("quality", node)({"question": "secret"}) == {"ok": True}
    assert not any(r.name == LOGGER.name for r in caplog.records)


def test_enabled_success_redacts_state(monkeypatch):
    monkeypatch.setenv("DATACREW_OBSERVABILITY", "1")
    captured = []
    class Capture(logging.Handler):
        def emit(self, record):
            captured.append(json.loads(record.getMessage()))
    handler = Capture()
    LOGGER.addHandler(handler)
    try:
        result = observe_agent("sql_analyst", lambda s: {"result": s["question"]})(
            {"question": "PRIVATE QUESTION", "token": "PRIVATE TOKEN"})
    finally:
        LOGGER.removeHandler(handler)
    assert result == {"result": "PRIVATE QUESTION"}
    assert len(captured) == 1
    entry = captured[0]
    assert entry["agent"] == "sql_analyst" and entry["status"] == "completed"
    assert entry["duration_ms"] >= 0
    assert "PRIVATE" not in json.dumps(entry)


def test_enabled_failure_logs_type_and_reraises(monkeypatch):
    monkeypatch.setenv("DATACREW_OBSERVABILITY", "1")
    captured = []
    class Capture(logging.Handler):
        def emit(self, record):
            captured.append(json.loads(record.getMessage()))
    handler = Capture()
    LOGGER.addHandler(handler)
    def broken(state):
        raise ValueError("SECRET ERROR DETAIL")
    try:
        with pytest.raises(ValueError, match="SECRET ERROR DETAIL"):
            observe_agent("validator", broken)({"question": "secret"})
    finally:
        LOGGER.removeHandler(handler)
    assert captured[0]["status"] == "failed"
    assert captured[0]["error_type"] == "ValueError"
    assert "SECRET" not in json.dumps(captured)


def test_wrapper_preserves_metadata_and_identity_when_disabled(monkeypatch):
    monkeypatch.setenv("DATACREW_OBSERVABILITY", "0")
    def worker(state):
        return state
    wrapped = observe_agent("worker", worker)
    assert wrapped.__name__ == "worker"
    state = {"dataset_id": "test"}
    assert wrapped(state) is state
