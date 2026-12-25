import json
import logging
import pytest
from backend.app.services.llm_usage import token_counts, invoke_planner_with_usage
from backend.app.services.agent_observability import LOGGER


class Message:
    usage_metadata = {"input_tokens": 80, "output_tokens": 20, "total_tokens": 100}
    response_metadata = {}


class FakeChain:
    def __init__(self, response):
        self.response = response
    def invoke(self, messages):
        return self.response


class FakeModel:
    def __init__(self, response):
        self.response = response
        self.raw_requested = None
    def with_structured_output(self, schema, include_raw=False):
        self.raw_requested = include_raw
        return FakeChain(self.response)


def test_provider_token_extraction():
    assert token_counts(Message()) == {"input_tokens": 80, "output_tokens": 20, "total_tokens": 100}
    class Alternate:
        usage_metadata = {}
        response_metadata = {"token_usage": {"prompt_tokens": 4, "completion_tokens": 3, "total_tokens": 7}}
    assert token_counts(Alternate())["total_tokens"] == 7
    assert token_counts(None)["total_tokens"] is None


def test_disabled_preserves_original_planner_path(monkeypatch):
    monkeypatch.setenv("DATACREW_OBSERVABILITY", "0")
    model = FakeModel({"tasks": ["sql_analyst"]})
    assert invoke_planner_with_usage(model, dict, [("human", "secret")]) == {"tasks": ["sql_analyst"]}
    assert model.raw_requested is False


def test_enabled_logs_usage_without_prompt(monkeypatch):
    monkeypatch.setenv("DATACREW_OBSERVABILITY", "1")
    model = FakeModel({"raw": Message(), "parsed": {"tasks": ["sql_analyst"]}, "parsing_error": None})
    records = []
    class Capture(logging.Handler):
        def emit(self, record):
            records.append(json.loads(record.getMessage()))
    handler = Capture()
    LOGGER.addHandler(handler)
    try:
        assert invoke_planner_with_usage(model, dict, [("human", "SECRET PROMPT")])["tasks"] == ["sql_analyst"]
    finally:
        LOGGER.removeHandler(handler)
    assert model.raw_requested is True
    assert len(records) == 1 and records[0]["total_tokens"] == 100
    assert records[0]["status"] == "completed"
    assert "SECRET" not in json.dumps(records)


def test_parse_failure_does_not_leak_content(monkeypatch):
    monkeypatch.setenv("DATACREW_OBSERVABILITY", "1")
    model = FakeModel({"raw": Message(), "parsed": None, "parsing_error": ValueError("PRIVATE")})
    records = []
    class Capture(logging.Handler):
        def emit(self, record):
            records.append(json.loads(record.getMessage()))
    handler = Capture()
    LOGGER.addHandler(handler)
    try:
        with pytest.raises(ValueError, match="parsing failed"):
            invoke_planner_with_usage(model, dict, [("human", "PRIVATE")])
    finally:
        LOGGER.removeHandler(handler)
    assert records[0]["status"] == "failed"
    assert records[0]["error_type"] == "ValueError"
    assert "PRIVATE" not in json.dumps(records)
