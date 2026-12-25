"""Run with: uv run python -m scripts.llm_usage_demo (no API request)."""
import os
from backend.app.services.llm_usage import invoke_planner_with_usage


class DemoMessage:
    usage_metadata = {"input_tokens": 12, "output_tokens": 5, "total_tokens": 17}
    response_metadata = {}


class DemoModel:
    def with_structured_output(self, schema, include_raw=False):
        return self
    def invoke(self, messages):
        return {"raw": DemoMessage(), "parsed": {"tasks": ["sql_analyst"]}, "parsing_error": None}


def main():
    os.environ["DATACREW_OBSERVABILITY"] = "1"
    result = invoke_planner_with_usage(DemoModel(), dict, [("human", "not logged")])
    print("Demo complete:", result["tasks"])
    print("Demo token counts are synthetic; real counts require Groq usage metadata.")


if __name__ == "__main__":
    main()
