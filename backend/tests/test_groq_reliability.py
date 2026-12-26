import pytest
from backend.app.services.groq_reliability import retry_groq_planner, AdvancedSQLPlannerError

class FakeAPIError(Exception):
    def __init__(self, status_code):
        self.status_code = status_code
        super().__init__("sensitive provider detail")

def test_success_without_retry():
    calls = []
    @retry_groq_planner(attempts=2, sleep=lambda seconds: None)
    def planner():
        calls.append(1)
        return {"metrics": []}
    assert planner() == {"metrics": []}
    assert len(calls) == 1

def test_rate_limit_retries_once():
    calls, delays = [], []
    @retry_groq_planner(attempts=2, sleep=delays.append)
    def planner():
        calls.append(1)
        if len(calls) == 1:
            raise FakeAPIError(429)
        return "ok"
    assert planner() == "ok"
    assert len(calls) == 2
    assert delays == [0.5]

def test_timeout_exhaustion_is_sanitized():
    calls = []
    @retry_groq_planner(attempts=2, sleep=lambda _: None)
    def planner():
        calls.append(1)
        raise TimeoutError("secret")
    with pytest.raises(AdvancedSQLPlannerError, match="temporarily unavailable") as exc:
        planner()
    assert "secret" not in str(exc.value)
    assert len(calls) == 2

def test_bad_request_is_not_retried():
    calls = []
    @retry_groq_planner(attempts=2, sleep=lambda _: None)
    def planner():
        calls.append(1)
        raise FakeAPIError(400)
    with pytest.raises(AdvancedSQLPlannerError, match="valid plan"):
        planner()
    assert len(calls) == 1

def test_schema_error_is_not_retried():
    calls = []
    @retry_groq_planner(attempts=2, sleep=lambda _: None)
    def planner():
        calls.append(1)
        raise ValueError("invalid schema")
    with pytest.raises(AdvancedSQLPlannerError, match="valid plan"):
        planner()
    assert len(calls) == 1

def test_invalid_retry_config():
    with pytest.raises(ValueError):
        retry_groq_planner(attempts=0)
