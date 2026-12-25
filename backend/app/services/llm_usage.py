"""Privacy-preserving usage instrumentation for LangChain structured output."""
import json
import logging
import time
from datetime import datetime, timezone
from backend.app.services.agent_observability import enabled, configure_observability, LOGGER
from backend.app.services.structured_fallback import invoke_structured_with_fallback


def _nonnegative_int(value):
    if type(value) is not int or value < 0:
        return None
    return value


def token_counts(message):
    """Read actual provider usage; missing values remain None (never estimates)."""
    usage = getattr(message, "usage_metadata", None) or {}
    metadata = getattr(message, "response_metadata", None) or {}
    provider = metadata.get("token_usage") or metadata.get("usage") or {}
    if not isinstance(usage, dict):
        usage = {}
    if not isinstance(provider, dict):
        provider = {}
    return {
        "input_tokens": _nonnegative_int(usage.get("input_tokens", provider.get("prompt_tokens"))),
        "output_tokens": _nonnegative_int(usage.get("output_tokens", provider.get("completion_tokens"))),
        "total_tokens": _nonnegative_int(usage.get("total_tokens", provider.get("total_tokens"))),
    }


def invoke_planner_with_usage(model, schema, messages):
    """Return parsed schema; record raw-message token metadata when enabled.

    The raw LLM message and input messages are never logged or persisted here.
    """
    if not enabled():
        return invoke_structured_with_fallback(model, schema, messages)
    configure_observability()
    started = time.perf_counter()
    status, error_type, counts = "completed", None, {
        "input_tokens": None, "output_tokens": None, "total_tokens": None}
    try:
        response = invoke_structured_with_fallback(model, schema, messages, include_raw=True)
        if not isinstance(response, dict) or "parsed" not in response:
            raise ValueError("Unexpected structured LLM response")
        counts = token_counts(response.get("raw"))
        if response.get("parsing_error") is not None or response["parsed"] is None:
            raise ValueError("Structured LLM output parsing failed")
        return response["parsed"]
    except Exception as exc:
        status, error_type = "failed", type(exc).__name__
        raise
    finally:
        LOGGER.info(json.dumps({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event": "llm_usage", "component": "supervisor_planner",
            "status": status, "duration_ms": round((time.perf_counter() - started) * 1000, 3),
            "error_type": error_type, **counts,
        }, separators=(",", ":")))
