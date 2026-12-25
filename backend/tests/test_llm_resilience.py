import json
import logging
import pytest
from backend.app.services.agent_observability import LOGGER
from backend.app.services.llm_resilience import (
    PlannerUnavailable, invoke_with_resilience, is_transient,
)


class HTTPFailure(Exception):
    def __init__(self, status_code, message="SECRET"):
        super().__init__(message)
        self.status_code = status_code


def test_429_retries_once_then_succeeds():
    calls, sleeps = [], []
    def call():
        calls.append(1)
        if len(calls) == 1:
            raise HTTPFailure(429)
        return "ok"
    assert invoke_with_resilience(call, sleep=sleeps.append, jitter=lambda: 0) == "ok"
    assert len(calls) == 2 and sleeps == [0.5]


def test_503_retries_but_401_does_not():
    assert is_transient(HTTPFailure(503))
    assert not is_transient(HTTPFailure(401))
    calls = []
    def fail():
        calls.append(1)
        raise HTTPFailure(401)
    with pytest.raises(PlannerUnavailable, match="LLM planner unavailable"):
        invoke_with_resilience(fail, sleep=lambda x: None)
    assert len(calls) == 1


def test_timeout_retry_exhaustion_is_bounded():
    class APITimeoutError(Exception):
        pass
    calls = []
    def fail():
        calls.append(1)
        raise APITimeoutError("PRIVATE TOKEN")
    with pytest.raises(PlannerUnavailable):
        invoke_with_resilience(fail, sleep=lambda x: None, jitter=lambda: 0)
    assert len(calls) == 2


def test_retry_logs_are_redacted(monkeypatch):
    monkeypatch.setenv("DATACREW_OBSERVABILITY", "1")
    records = []
    class Capture(logging.Handler):
        def emit(self, record):
            records.append(json.loads(record.getMessage()))
    handler = Capture()
    LOGGER.addHandler(handler)
    try:
        with pytest.raises(PlannerUnavailable):
            invoke_with_resilience(lambda: (_ for _ in ()).throw(HTTPFailure(429, "SECRET API KEY")),
                                   sleep=lambda x: None, jitter=lambda: 0)
    finally:
        LOGGER.removeHandler(handler)
    assert [r["status"] for r in records] == ["retrying", "exhausted"]
    assert "SECRET" not in json.dumps(records)


def test_invalid_configuration_rejected():
    with pytest.raises(ValueError):
        invoke_with_resilience(lambda: 1, max_attempts=0)
