import json
import pytest
from pydantic import BaseModel
from backend.app.services.structured_fallback import invoke_structured_with_fallback
from backend.app.services.llm_resilience import PlannerUnavailable


class Plan(BaseModel):
    operation: str
    column: str


class ToolError(Exception):
    status_code = 400
    body = {"error": {"code": "tool_use_failed", "message": "SECRET PROVIDER MESSAGE"}}


class Unauthorized(Exception):
    status_code = 401


class FakeRaw:
    def __init__(self, content):
        self.content = content
        self.usage_metadata = {"input_tokens": 5, "output_tokens": 4, "total_tokens": 9}
        self.response_metadata = {}


class FakeChain:
    def __init__(self, error):
        self.error = error
    def invoke(self, messages):
        raise self.error


class FakeModel:
    def __init__(self, error, content):
        self.error, self.content, self.fallback_calls = error, content, 0
    def with_structured_output(self, schema, include_raw=False):
        return FakeChain(self.error)
    def invoke(self, messages):
        self.fallback_calls += 1
        return FakeRaw(self.content)


def test_tool_failure_falls_back_to_validated_json():
    model = FakeModel(ToolError(), '{"operation":"count","column":"revenue"}')
    response = invoke_structured_with_fallback(model, Plan, [("human", "Count revenue")], include_raw=True)
    assert response["parsed"].operation == "count"
    assert response["parsed"].column == "revenue"
    assert response["raw"].usage_metadata["total_tokens"] == 9
    assert model.fallback_calls == 1


def test_other_400_does_not_fallback():
    model = FakeModel(Unauthorized(), '{"operation":"count","column":"revenue"}')
    with pytest.raises(PlannerUnavailable):
        invoke_structured_with_fallback(model, Plan, [("human", "Count revenue")])
    assert model.fallback_calls == 0


def test_invalid_json_is_rejected():
    model = FakeModel(ToolError(), '```json not allowed ```')
    with pytest.raises(PlannerUnavailable):
        invoke_structured_with_fallback(model, Plan, [("human", "Count revenue")])
    assert model.fallback_calls == 1


def test_invalid_schema_is_rejected():
    model = FakeModel(ToolError(), '{"operation":"count","column":null}')
    with pytest.raises(PlannerUnavailable):
        invoke_structured_with_fallback(model, Plan, [("human", "Count revenue")])
    assert model.fallback_calls == 1
